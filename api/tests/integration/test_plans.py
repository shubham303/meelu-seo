import base64
import hashlib
import hmac
import json
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from src.agent_runner import live_endpoints
from src.agent_runner.app import app as runner_app
from src.agent_schedule.constants import NO_CREDITS, SUBSCRIPTION
from src.agent_schedule.repository import site_agent_runs
from src.agent_schedule.service import agent_schedule_service
from src.core.database import unit_of_work
from src.crawl_jobs.models.site_crawl_job import SiteCrawlJob
from src.providers.errors import NoCreditsError
from src.providers.registry import Caller
from src.settings import settings
from src.site_pages.llm_extraction.service import site_page_llm_extraction_service
from src.subscription import credits, dodo
from src.subscription.access import AI_UPGRADE, WRITER_UPGRADE
from src.subscription.credits import add_months, monthly_periods, usage_window
from src.subscription.models.credit_grant import CreditGrant
from src.subscription.plans import MICROS_PER_CREDIT, PLANS_BY_KEY
from src.subscription.repository import account_subscriptions, credit_grants
from src.subscription.schemas import SubscriptionRecord
from src.subscription.service import PACKS_NEED_A_PLAN, subscription_service
from tests.conftest import clear_crawls, signup
from tests.integration.plan_helpers import set_balance, user_id_of
from tests.integration.providers.test_providers import StableAdapter, ThingFacade

SECRET = "whsec_" + base64.b64encode(b"meelu-test-webhook-secret").decode()
PRODUCTS = {
    ("starter", "monthly"): "pdt_starter_m",
    ("starter", "yearly"): "pdt_starter_y",
    ("growth", "monthly"): "pdt_growth_m",
    ("growth", "yearly"): "pdt_growth_y",
    ("pro", "monthly"): "pdt_pro_m",
    ("pro", "yearly"): "pdt_pro_y",
}


PACK = "pdt_credit_pack"


@pytest.fixture
def dodo_config(monkeypatch):
    monkeypatch.setattr(settings, "dodo_payments_api_key", "test-key")
    monkeypatch.setattr(settings, "dodo_payments_webhook_secret", SECRET)
    monkeypatch.setattr(settings, "dodo_payments_credit_pack_product_id", PACK)
    monkeypatch.setattr(settings, "plan_credit_pack_credits", 1000)
    monkeypatch.setattr(settings, "plan_credit_pack_cents", 1500)
    for (plan, period), product in PRODUCTS.items():
        monkeypatch.setattr(settings, f"dodo_payments_{plan}_{period}_product_id", product)


@pytest.fixture
def fake_dodo(monkeypatch, dodo_config):
    calls: list[tuple] = []
    state: dict = {}

    async def create_checkout(plan_key, period, customer, metadata):
        calls.append(("checkout", plan_key, period, metadata))
        return "https://checkout.dodo/test"

    async def create_pack_checkout(quantity, customer, metadata):
        calls.append(("pack_checkout", quantity, metadata))
        return "https://checkout.dodo/pack"

    async def change_plan(sub_id, plan_key, period, *, now, replace_scheduled, keep_cycle=True):
        calls.append(("change", plan_key, period, now, replace_scheduled, keep_cycle))
        if now:
            state["product_id"] = PRODUCTS[(plan_key, period)]

    async def cancel_scheduled_change(sub_id):
        calls.append(("cancel_scheduled",))

    async def set_cancel_at_period_end(sub_id, cancel):
        calls.append(("cancel_at_end", cancel))

    async def get_subscription(sub_id):
        return subscription_payload(sub_id, state["user_id"], state["product_id"])

    async def get_payment(payment_id):
        calls.append(("get_payment", payment_id))
        return state["payments"][payment_id]

    monkeypatch.setattr(dodo, "create_checkout", create_checkout)
    monkeypatch.setattr(dodo, "create_pack_checkout", create_pack_checkout)
    monkeypatch.setattr(dodo, "change_plan", change_plan)
    monkeypatch.setattr(dodo, "cancel_scheduled_change", cancel_scheduled_change)
    monkeypatch.setattr(dodo, "set_cancel_at_period_end", set_cancel_at_period_end)
    monkeypatch.setattr(dodo, "get_subscription", get_subscription)
    monkeypatch.setattr(dodo, "get_payment", get_payment)
    state["payments"] = {}
    return calls, state


ANCHOR = datetime.now(UTC)


def subscription_payload(sub_id, user_id, product_id, status="active", **extra):
    now = ANCHOR
    return {
        "subscription_id": sub_id,
        "status": status,
        "product_id": product_id,
        "customer": {"customer_id": "cus_test"},
        "metadata": {"meelu_user_id": user_id},
        "previous_billing_date": (now - timedelta(days=10)).isoformat(),
        "next_billing_date": (now + timedelta(days=20)).isoformat(),
        "cancel_at_next_billing_date": False,
        **extra,
    }


def signed(body: dict) -> tuple[bytes, dict[str, str]]:
    raw = json.dumps(body).encode()
    webhook_id, stamp = f"msg_{uuid.uuid4().hex}", str(int(time.time()))
    key = base64.b64decode(SECRET.removeprefix("whsec_"))
    digest = hmac.new(key, f"{webhook_id}.{stamp}.".encode() + raw, hashlib.sha256).digest()
    return raw, {
        "webhook-id": webhook_id,
        "webhook-timestamp": stamp,
        "webhook-signature": "v1," + base64.b64encode(digest).decode(),
        "content-type": "application/json",
    }


async def send_event(client, kind, data, at=None):
    body = {
        "type": kind,
        "timestamp": (at or datetime.now(UTC)).isoformat(),
        "data": data,
    }
    raw, headers = signed(body)
    return await client.post("/api/v1/payments/webhooks/dodo", content=raw, headers=headers)


async def add_site(client, prefix="site"):
    domain = f"{prefix}-{uuid.uuid4().hex[:8]}.com"
    return await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": prefix}
    )


async def free_site(client, email):
    await signup(client, email, plan="free")
    r = await add_site(client, "free")
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def queued_agents(site_id: str) -> set[str]:
    async with unit_of_work() as db:
        rows = await db.execute(
            text("select agent_key from site_agent_runs where site_id = :s"), {"s": site_id}
        )
        return {r[0] for r in rows}


async def current_plan(client) -> dict:
    r = await client.get("/api/v1/plan")
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def credits_of(client) -> dict:
    return (await current_plan(client))["credits"]


async def next_month(user_id: str) -> None:
    async with unit_of_work() as db:
        for grant in (
            await db.execute(
                select(CreditGrant).where(CreditGrant.user_id == user_id).order_by(CreditGrant.seq)
            )
        ).scalars():
            grant.created_at = add_months(grant.created_at, -1)
            if grant.period_start is not None:
                grant.period_start = add_months(grant.period_start, -1)
            kind, _, start = grant.ref.partition(":")
            if kind == "monthly":
                grant.ref = f"monthly:{add_months(datetime.fromisoformat(start), -1).isoformat()}"
            else:
                grant.ref = f"{grant.ref}:earlier"
            await db.flush()
        for table in ("provider_call", "llm_call"):
            await db.execute(
                text(
                    f"update {table} set created_at = created_at - interval '1 month' "
                    "where user_id = :u"
                ),
                {"u": user_id},
            )


async def test_me_and_plan_report_the_plan_its_desks_and_credits(client, email):
    await signup(client, email, plan="free")
    me = (await client.get("/api/auth/me")).json()["data"]
    assert me["plan"] == "free"
    assert sorted(me["desks"]) == ["content", "technical-seo"]
    assert me["ai"] is False

    plan = await current_plan(client)
    assert plan["current"]["plan"] == "free"
    assert plan["current"]["period"] is None
    assert [p["key"] for p in plan["plans"]] == ["free", "starter", "growth", "pro"]
    assert [p["monthlyCredits"] for p in plan["plans"]] == [0, 2_000, 6_250, 12_500]
    assert [p["rolloverCredits"] for p in plan["plans"]] == [0, 6_000, 18_750, 37_500]
    credits_view = plan["credits"]
    assert credits_view["balance"] == 0
    assert credits_view["planCredits"] == 0
    assert credits_view["extraCredits"] == 0
    assert credits_view["monthlyGrant"] == 0
    assert credits_view["grantedThisMonth"] == 0
    assert credits_view["usedThisMonth"] == 0
    assert credits_view["rolloverCap"] == 0
    assert plan["creditPack"] == {"available": False, "credits": 500, "cents": 500}
    assert await monthly_grants(me["id"]) == []

    async with unit_of_work() as db:
        now = datetime.now(UTC)
        await subscription_service.grant(
            db, me["id"], "growth", "yearly", now, now + timedelta(days=365)
        )
    me = (await client.get("/api/auth/me")).json()["data"]
    assert me["plan"] == "growth"
    assert me["ai"] is True
    assert {"geo", "social", "local-seo", "seo"} <= set(me["desks"])
    plan = await current_plan(client)
    assert plan["current"]["period"] == "yearly"
    assert plan["credits"]["balance"] == 6_250
    assert plan["credits"]["monthlyGrant"] == 6_250
    assert plan["maxSites"] == 3


async def test_the_scheduler_queues_only_model_free_agents_on_free(client, email):
    site = await free_site(client, email)
    async with unit_of_work() as db:
        await agent_schedule_service.plan_queue(db)
    assert await queued_agents(site["id"]) == {"site-audit"}

    async with unit_of_work() as db:
        now = datetime.now(UTC)
        await subscription_service.grant(
            db, await user_id_of(client), "starter", "monthly", now, now + timedelta(days=30)
        )
        await agent_schedule_service.plan_queue(db)
    assert {"site-audit", "striking-distance"} <= await queued_agents(site["id"])


async def test_a_model_agent_waits_and_is_refused_on_free(client, email):
    site = await free_site(client, email)
    user_id = await user_id_of(client)
    async with unit_of_work() as db:
        run = await site_agent_runs.create(db, user_id, site["id"], "striking-distance", 1)
        plan = await agent_schedule_service.prepare(db, await site_agent_runs.get(db, run.id))
    assert plan.finished is not None
    assert (plan.finished.status, plan.finished.skip_reason) == ("waiting", SUBSCRIPTION)

    r = await client.post(
        "/api/v1/site/agent-runs",
        json={"agentKey": "low-ctr-titles"},
        headers={"x-meelu-site": site["id"]},
    )
    assert r.status_code == 402, r.text


async def test_background_runs_use_credits_and_wait_when_none_are_left(client, email):
    await signup(client, email, plan="starter")
    site = (await add_site(client)).json()["data"]
    user_id = await user_id_of(client)
    before = await credits_of(client)

    await ThingFacade([StableAdapter(cost=30_000)]).get(Caller(user_id=user_id), uuid.uuid4().hex)
    after = await credits_of(client)
    assert after["balance"] == before["balance"] - 3
    assert after["usedThisMonth"] == 3

    await set_balance(user_id, 0)
    async with unit_of_work() as db:
        run = await site_agent_runs.create(db, user_id, site["id"], "striking-distance", 1)
        plan = await agent_schedule_service.prepare(db, await site_agent_runs.get(db, run.id))
    assert plan.finished is not None
    assert (plan.finished.status, plan.finished.skip_reason) == ("waiting", NO_CREDITS)

    r = await client.post(
        "/api/v1/site/agent-runs",
        json={"agentKey": "low-ctr-titles"},
        headers={"x-meelu-site": site["id"]},
    )
    assert r.status_code == 402
    assert r.json()["error"]["code"] == "no_credits"


async def test_the_scope_hides_desks_outside_the_plan(client, email):
    site = await free_site(client, email)
    headers = {"x-meelu-site": site["id"]}
    r = await client.get("/api/v1/agent/scope", params={"action": "ask-seo"}, headers=headers)
    assert r.status_code == 402, r.text

    for action in ("content-draft", "ask-content"):
        r = await client.get("/api/v1/agent/scope", params={"action": action}, headers=headers)
        assert r.status_code == 402, r.text
        assert r.json()["error"]["message"] == WRITER_UPGRADE


async def test_the_scope_offers_only_plan_desks(client, email):
    await signup(client, email, plan="starter")
    site = (await add_site(client)).json()["data"]
    headers = {"x-meelu-site": site["id"]}
    r = await client.get("/api/v1/agent/scope", params={"action": "content-draft"}, headers=headers)
    assert r.status_code == 200, r.text
    assert "internal-links" not in r.json()["data"]["loadedDesks"]


async def runner_client(client):
    return AsyncClient(
        transport=ASGITransport(app=runner_app), base_url="https://test", cookies=client.cookies
    )


async def test_free_has_no_ai_and_keeps_writing_by_hand(client, email, monkeypatch):
    site = await free_site(client, email)
    user_id = await user_id_of(client)
    headers = {"x-meelu-site": site["id"]}

    r = await client.post(
        "/api/v1/content/pieces",
        json={"title": "A page I wrote", "bodyMarkdown": "# A page I wrote\n\nHello."},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    piece_id = r.json()["data"]["id"]
    r = await client.patch(
        f"/api/v1/content/pieces/{piece_id}",
        json={"metaDescription": "A page about something I care about."},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    r = await client.get(f"/api/v1/content/pieces/{piece_id}/markdown", headers=headers)
    assert r.status_code == 200
    assert "Hello." in r.text

    async def no_stream(user_id, body):
        yield b": ok\n\n"

    monkeypatch.setattr(live_endpoints, "stream_turn", no_stream)
    async with await runner_client(client) as runner:
        for action in ("content-draft", "ask-content"):
            r = await runner.post(
                "/api/v1/agent/runner/turns",
                json={"action": action, "siteId": site["id"], "message": "write it"},
            )
            assert r.status_code == 402, r.text
            assert r.json()["error"]["message"] == AI_UPGRADE

    await set_balance(user_id, 0, 500)
    async with unit_of_work() as db:
        assert await credits.refusal(db, user_id) is None


async def test_chat_refuses_when_credits_run_out(client, email, monkeypatch):
    await signup(client, email, plan="starter")
    site = (await add_site(client)).json()["data"]
    await set_balance(await user_id_of(client), 0)

    async def no_stream(user_id, body):
        yield b": ok\n\n"

    monkeypatch.setattr(live_endpoints, "stream_turn", no_stream)
    async with await runner_client(client) as runner:
        r = await runner.post(
            "/api/v1/agent/runner/turns",
            json={
                "action": "content-draft",
                "siteId": site["id"],
                "message": "hi",
                "model": "own:anthropic/claude-haiku-5-5",
            },
        )
        assert r.status_code == 402
        error = r.json()["error"]
        assert error["code"] == "no_credits"
        assert error["message"].startswith("You have no credits left. Your plan adds more on ")
        assert error["message"].endswith(". Upgrade or buy more credits.")


async def test_a_free_site_is_never_described_by_a_model(client, email, monkeypatch):
    site = await free_site(client, email)
    async with await runner_client(client) as runner:
        started: list[str] = []
        monkeypatch.setattr(
            live_endpoints, "start_describe", lambda u, s: started.append(s) or True
        )
        r = await runner.post(f"/api/v1/agent/runner/sites/{site['id']}/describe")
        assert r.json()["data"] == {"started": False}
        assert started == []


async def test_paid_data_uses_credits_and_stops_when_they_run_out(client, email):
    await signup(client, email, plan="starter")
    user_id = await user_id_of(client)
    stable = StableAdapter(cost=30_000)
    facade = ThingFacade([stable])

    await facade.get(Caller(user_id=user_id), uuid.uuid4().hex)
    assert (await credits_of(client))["balance"] == 1_997

    await set_balance(user_id, 1)
    await facade.get(Caller(user_id=user_id), uuid.uuid4().hex)
    assert (await credits_of(client))["empty"] is True
    with pytest.raises(NoCreditsError, match="no credits left"):
        await facade.get(Caller(user_id=user_id), uuid.uuid4().hex)
    assert stable.calls == 2


async def test_plan_credits_roll_over_up_to_the_cap(client, email):
    await signup(client, email, plan="starter")
    user_id = await user_id_of(client)
    await ThingFacade([StableAdapter(cost=3_000_000)]).get(
        Caller(user_id=user_id), uuid.uuid4().hex
    )
    assert (await credits_of(client))["balance"] == 1_700

    await next_month(user_id)
    assert (await credits_of(client))["balance"] == 3_700
    await next_month(user_id)
    assert (await credits_of(client))["balance"] == 5_700
    await next_month(user_id)
    view = await credits_of(client)
    assert (view["balance"], view["planCredits"], view["grantedThisMonth"]) == (6_000, 6_000, 300)

    grants = (await client.get("/api/v1/plan/credits/grants")).json()["data"]
    assert [(g["kind"], g["credits"], g["cappedCredits"]) for g in grants[:2]] == [
        ("monthly", 300, 1_700),
        ("monthly", 2_000, 0),
    ]
    assert grants[0]["plan"] == "starter"


async def test_usage_spends_plan_credits_before_bought_ones(client, email):
    await signup(client, email, plan="starter")
    user_id = await user_id_of(client)
    await set_balance(user_id, 100, 1_000)
    await ThingFacade([StableAdapter(cost=1_000_000)]).get(
        Caller(user_id=user_id), uuid.uuid4().hex
    )
    view = await credits_of(client)
    assert (view["planCredits"], view["extraCredits"]) == (0, 1_000)
    await ThingFacade([StableAdapter(cost=2_000_000)]).get(
        Caller(user_id=user_id), uuid.uuid4().hex
    )
    view = await credits_of(client)
    assert (view["planCredits"], view["extraCredits"], view["balance"]) == (0, 800, 800)


async def test_page_classification_skips_a_free_site(client, email):
    site = await free_site(client, email)
    async with unit_of_work() as db:
        assert await site_page_llm_extraction_service.pending_sites(db, site["id"]) == []


async def test_the_website_limit_comes_from_the_plan(client, email):
    await signup(client, email, plan="starter")
    assert (await add_site(client)).status_code == 201
    r = await add_site(client)
    assert r.status_code == 403
    assert r.json()["error"] == {
        "code": "site_limit",
        "message": "Your plan allows 1 website. Upgrade for more.",
    }

    async with unit_of_work() as db:
        now = datetime.now(UTC)
        await subscription_service.grant(
            db, await user_id_of(client), "pro", "monthly", now, now + timedelta(days=30)
        )
    for _ in range(PLANS_BY_KEY["pro"].max_sites - 1):
        assert (await add_site(client)).status_code == 201
    r = await add_site(client)
    assert r.status_code == 403
    assert r.json()["error"]["message"] == (
        f"Need more than {PLANS_BY_KEY['pro'].max_sites} websites? Contact us at hello@meelu.tech."
    )


async def test_tracked_ai_search_questions_have_no_plan_cap(client, email):
    await signup(client, email, plan="starter")
    site = (await add_site(client)).json()["data"]
    headers = {"x-meelu-site": site["id"]}
    items = [{"text": f"question number {n}?"} for n in range(120)]
    r = await client.post("/api/v1/geo/queries", json=items, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["data"]["inserted"] == 120


async def test_checkout_from_free_and_webhooks_drive_the_plan(client, email, fake_dodo):
    calls, _ = fake_dodo
    site = await free_site(client, email)
    user_id = await user_id_of(client)
    await clear_crawls(site["id"])

    r = await client.post("/api/v1/plan/checkout", json={"plan": "growth", "period": "monthly"})
    assert r.status_code == 201, r.text
    assert r.json()["data"]["checkoutUrl"] == "https://checkout.dodo/test"
    assert calls[-1] == ("checkout", "growth", "monthly", {"meelu_user_id": user_id})

    data = subscription_payload(f"sub_{uuid.uuid4().hex}", user_id, PRODUCTS[("growth", "monthly")])
    assert (await send_event(client, "subscription.active", data)).status_code == 200
    plan = await current_plan(client)
    assert plan["current"]["plan"] == "growth"
    assert plan["current"]["status"] == "active"
    async with unit_of_work() as db:
        triggers = (
            (
                await db.execute(
                    select(SiteCrawlJob.trigger).where(SiteCrawlJob.site_id == site["id"])
                )
            )
            .scalars()
            .all()
        )
    assert triggers == ["plan_started"]

    r = await client.post("/api/v1/plan/checkout", json={"plan": "pro", "period": "monthly"})
    assert r.status_code == 409

    await send_event(client, "subscription.renewed", data)
    assert (await current_plan(client))["current"]["plan"] == "growth"

    await send_event(client, "subscription.on_hold", {**data, "status": "on_hold"})
    plan = await current_plan(client)
    assert (plan["current"]["plan"], plan["current"]["status"]) == ("free", "on_hold")
    assert (await client.get("/api/auth/me")).json()["data"]["plan"] == "free"

    await send_event(client, "subscription.active", data)
    assert (await current_plan(client))["current"]["plan"] == "growth"

    stale = datetime.now(UTC) - timedelta(hours=1)
    await send_event(client, "subscription.expired", {**data, "status": "expired"}, at=stale)
    assert (await current_plan(client))["current"]["plan"] == "growth"

    await send_event(
        client,
        "subscription.cancelled",
        {**data, "status": "cancelled", "cancel_at_next_billing_date": True},
    )
    plan = await current_plan(client)
    assert plan["current"]["plan"] == "growth"
    assert plan["current"]["cancelAtPeriodEnd"] is True

    await send_event(client, "subscription.expired", {**data, "status": "expired"})
    assert (await current_plan(client))["current"]["plan"] == "free"


async def test_a_bad_signature_is_rejected(client, email, dodo_config):
    raw, headers = signed({"type": "subscription.active", "data": {}})
    headers["webhook-signature"] = "v1,AAAA"
    r = await client.post("/api/v1/payments/webhooks/dodo", content=raw, headers=headers)
    assert r.status_code == 401


async def subscribed(client, email, fake_dodo, plan, period):
    _, state = fake_dodo
    await signup(client, email, plan="free")
    user_id = await user_id_of(client)
    state.update(
        user_id=user_id, product_id=PRODUCTS[(plan, period)], sub=f"sub_{uuid.uuid4().hex}"
    )
    await send_event(
        client,
        "subscription.active",
        subscription_payload(state["sub"], user_id, state["product_id"]),
    )
    return user_id


async def test_an_upgrade_is_prorated_now_and_adds_credits_now(client, email, fake_dodo):
    calls, _ = fake_dodo
    user_id = await subscribed(client, email, fake_dodo, "starter", "monthly")

    r = await client.post(
        "/api/v1/plan/change/preview", json={"plan": "growth", "period": "monthly"}
    )
    assert r.status_code == 200, r.text
    preview = r.json()["data"]
    assert preview["timing"] == "now"
    difference = PLANS_BY_KEY["growth"].monthly_cents - PLANS_BY_KEY["starter"].monthly_cents
    assert 0 < preview["chargeTodayCents"] < difference
    assert preview["renewalCents"] == PLANS_BY_KEY["growth"].monthly_cents

    r = await client.post("/api/v1/plan/change", json={"plan": "growth", "period": "monthly"})
    assert r.status_code == 200, r.text
    assert calls[-1] == ("change", "growth", "monthly", True, False, True)
    plan = r.json()["data"]
    assert plan["current"]["plan"] == "growth"
    added = plan["credits"]["balance"] - PLANS_BY_KEY["starter"].monthly_credits
    assert 0 < added < 3_500
    assert plan["credits"]["monthlyGrant"] == PLANS_BY_KEY["growth"].monthly_credits
    grants = (await client.get("/api/v1/plan/credits/grants")).json()["data"]
    assert [(g["kind"], g["plan"]) for g in grants] == [
        ("upgrade", "growth"),
        ("monthly", "starter"),
    ]
    assert grants[0]["credits"] == added
    assert user_id


async def test_a_downgrade_waits_for_renewal_and_can_be_dropped(client, email, fake_dodo):
    calls, state = fake_dodo
    user_id = await subscribed(client, email, fake_dodo, "pro", "monthly")

    r = await client.post(
        "/api/v1/plan/change/preview", json={"plan": "starter", "period": "monthly"}
    )
    assert r.json()["data"]["timing"] == "renewal"
    assert r.json()["data"]["chargeTodayCents"] == 0

    r = await client.post("/api/v1/plan/change", json={"plan": "starter", "period": "monthly"})
    assert r.status_code == 200, r.text
    assert calls[-1] == ("change", "starter", "monthly", False, True, True)
    current = r.json()["data"]["current"]
    assert (current["plan"], current["scheduledPlan"]) == ("pro", "starter")
    assert current["renewalCents"] == PLANS_BY_KEY["starter"].monthly_cents

    r = await client.post("/api/v1/plan/change/cancel")
    assert calls[-1] == ("cancel_scheduled",)
    assert r.json()["data"]["current"]["scheduledPlan"] is None

    assert (await credits_of(client))["balance"] == 12_500
    await client.post("/api/v1/plan/change", json={"plan": "starter", "period": "monthly"})
    now = datetime.now(UTC)
    renewed = subscription_payload(
        state["sub"],
        user_id,
        PRODUCTS[("starter", "monthly")],
        previous_billing_date=now.isoformat(),
        next_billing_date=(now + timedelta(days=30)).isoformat(),
    )
    await send_event(client, "subscription.renewed", renewed)
    plan = await current_plan(client)
    assert (plan["current"]["plan"], plan["current"]["scheduledPlan"]) == ("starter", None)
    assert plan["credits"]["balance"] == 12_500
    assert plan["credits"]["rolloverCap"] == 6_000
    newest = (await client.get("/api/v1/plan/credits/grants")).json()["data"][0]
    assert (newest["plan"], newest["credits"], newest["cappedCredits"]) == ("starter", 0, 2_000)


async def test_yearly_to_monthly_is_a_downgrade_and_cancel_ends_at_period_end(
    client, email, fake_dodo
):
    calls, _ = fake_dodo
    await subscribed(client, email, fake_dodo, "growth", "yearly")
    r = await client.post(
        "/api/v1/plan/change/preview", json={"plan": "growth", "period": "monthly"}
    )
    assert r.json()["data"]["timing"] == "renewal"

    r = await client.post("/api/v1/plan/cancel")
    assert r.status_code == 200, r.text
    assert calls[-1] == ("cancel_at_end", True)
    assert r.json()["data"]["current"]["cancelAtPeriodEnd"] is True
    assert r.json()["data"]["current"]["plan"] == "growth"

    r = await client.post("/api/v1/plan/resume")
    assert calls[-1] == ("cancel_at_end", False)
    assert r.json()["data"]["current"]["cancelAtPeriodEnd"] is False


def record(start: datetime, plan="growth", status="active") -> SubscriptionRecord:
    return SubscriptionRecord(
        user_id="u",
        plan=plan,
        period="yearly",
        status=status,
        dodo_subscription_id="sub",
        dodo_customer_id=None,
        current_period_start=start,
        current_period_end=start + timedelta(days=365),
        cancel_at_period_end=False,
        scheduled_plan=None,
        scheduled_period=None,
        plan_credits_micros=0,
        extra_credits_micros=0,
        settled_usage_micros=0,
        dodo_event_at=None,
    )


def test_a_yearly_plan_refills_every_month_on_its_billing_day():
    start = datetime(2026, 1, 31, 9, tzinfo=UTC)
    now = datetime(2026, 3, 15, tzinfo=UTC)
    assert usage_window(record(start), now) == (
        datetime(2026, 2, 28, 9, tzinfo=UTC),
        datetime(2026, 3, 31, 9, tzinfo=UTC),
    )
    assert usage_window(record(start, status="expired"), now) == (
        datetime(2026, 3, 1, tzinfo=UTC),
        datetime(2026, 4, 1, tzinfo=UTC),
    )


def pack_payment(user_id: str, payment_id: str, quantity: int = 2, **extra) -> dict:
    return {
        "payment_id": payment_id,
        "subscription_id": None,
        "subscription_ids": [],
        "status": "succeeded",
        "total_amount": 1500 * quantity,
        "tax": 0,
        "currency": "USD",
        "customer": {"customer_id": "cus_test"},
        "product_cart": [{"product_id": PACK, "quantity": quantity}],
        "metadata": {"meelu_user_id": user_id, "meelu_credit_packs": str(quantity)},
        **extra,
    }


async def pay(client, state, payment: dict, body: dict | None = None):
    state["payments"][payment["payment_id"]] = payment
    return await send_event(client, "payment.succeeded", body or payment)


async def test_credit_packs_are_bought_granted_once_and_never_capped(client, email, fake_dodo):
    calls, state = fake_dodo
    await signup(client, email, plan="starter")
    user_id = await user_id_of(client)
    assert (await current_plan(client))["creditPack"]["available"] is True

    r = await client.post("/api/v1/plan/credits/checkout", json={"quantity": 2})
    assert r.status_code == 201, r.text
    assert r.json()["data"]["checkoutUrl"] == "https://checkout.dodo/pack"
    assert calls[-1] == (
        "pack_checkout",
        2,
        {"meelu_user_id": user_id, "meelu_credit_packs": "2"},
    )
    assert (
        await client.post("/api/v1/plan/credits/checkout", json={"quantity": 11})
    ).status_code == 400

    await set_balance(user_id, 6_000)
    payment = pack_payment(user_id, f"pay_{uuid.uuid4().hex}")
    assert (await pay(client, state, payment)).status_code == 200
    assert (await pay(client, state, payment)).status_code == 200
    view = await credits_of(client)
    assert (view["planCredits"], view["extraCredits"], view["balance"]) == (6_000, 2_000, 8_000)

    await next_month(user_id)
    view = await credits_of(client)
    assert (view["planCredits"], view["extraCredits"]) == (6_000, 2_000)
    grants = (await client.get("/api/v1/plan/credits/grants")).json()["data"]
    assert [(g["kind"], g["credits"], g["cappedCredits"]) for g in grants[:2]] == [
        ("monthly", 0, 2_000),
        ("pack", 2_000, 0),
    ]


async def extra_credits(client) -> int:
    return (await credits_of(client))["extraCredits"]


async def test_a_credit_pack_payment_is_checked_before_credits_are_added(client, email, fake_dodo):
    calls, state = fake_dodo
    await signup(client, email, plan="free")
    user_id = await user_id_of(client)

    def payment(**extra):
        return pack_payment(user_id, f"pay_{uuid.uuid4().hex}", **extra)

    refused = [
        payment(status="failed"),
        payment(status="processing"),
        payment(product_cart=[{"product_id": "pdt_starter_m", "quantity": 2}]),
        payment(
            product_cart=[
                {"product_id": PACK, "quantity": 2},
                {"product_id": "pdt_starter_m", "quantity": 1},
            ]
        ),
        payment(product_cart=[]),
        payment(metadata={"meelu_user_id": user_id, "meelu_credit_packs": "1"}),
        payment(
            quantity=11,
            total_amount=1500 * 11,
            metadata={"meelu_user_id": user_id, "meelu_credit_packs": "11"},
        ),
        payment(currency="EUR"),
        payment(total_amount=0),
        payment(total_amount=3000, tax=3000),
        payment(subscription_ids=["sub_x"]),
        payment(metadata={"meelu_credit_packs": "2"}),
        payment(metadata={"meelu_user_id": "user_missing", "meelu_credit_packs": "2"}),
    ]
    for bad in refused:
        assert (await pay(client, state, bad)).status_code == 200
    assert await extra_credits(client) == 0

    lying = payment(status="failed")
    r = await pay(client, state, lying, {**lying, "status": "succeeded"})
    assert r.status_code == 200
    assert await extra_credits(client) == 0
    assert ("get_payment", lying["payment_id"]) in calls

    renewal = payment(subscription_id="sub_renewal")
    await pay(client, state, renewal)
    assert ("get_payment", renewal["payment_id"]) not in calls

    other = payment()
    await send_event(client, "payment.processing", other)
    assert await extra_credits(client) == 0

    taxed = payment(total_amount=3000 + 540, tax=540)
    await pay(client, state, taxed)
    assert await extra_credits(client) == 2_000

    await pay(client, state, taxed)
    assert await extra_credits(client) == 2_000

    underpaid = payment(total_amount=1500)
    await pay(client, state, underpaid)
    assert await extra_credits(client) == 3_000

    discounted = payment(total_amount=750, discounts=[{"discount_id": "dsc_half"}])
    await pay(client, state, discounted)
    assert await extra_credits(client) == 3_500

    grants = (await client.get("/api/v1/plan/credits/grants")).json()["data"]
    assert [g["credits"] for g in grants if g["kind"] == "pack"] == [500, 1_000, 2_000]


async def test_a_credit_pack_must_come_from_the_users_dodo_customer(client, email, fake_dodo):
    _, state = fake_dodo
    user_id = await subscribed(client, email, fake_dodo, "starter", "monthly")
    stranger = pack_payment(
        user_id, f"pay_{uuid.uuid4().hex}", customer={"customer_id": "cus_someone_else"}
    )
    await pay(client, state, stranger)
    assert await extra_credits(client) == 0

    await pay(client, state, pack_payment(user_id, f"pay_{uuid.uuid4().hex}", quantity=1))
    assert await extra_credits(client) == 1_000


async def test_a_first_credit_pack_remembers_the_dodo_customer(client, email, fake_dodo):
    _, state = fake_dodo
    await signup(client, email, plan="free")
    user_id = await user_id_of(client)
    await pay(client, state, pack_payment(user_id, f"pay_{uuid.uuid4().hex}", quantity=1))
    async with unit_of_work() as db:
        found = await account_subscriptions.get(db, user_id)
    assert found is not None and found.dodo_customer_id == "cus_test"


async def idle(user_id: str, months: int) -> None:
    async with unit_of_work() as db:
        await db.execute(
            text(
                "update credit_grants set "
                "period_start = period_start - make_interval(months => :m), "
                "created_at = created_at - make_interval(months => :m), "
                "ref = ref || '-idle' "
                "where user_id = :u"
            ),
            {"u": user_id, "m": months},
        )


async def monthly_grants(user_id: str) -> list[tuple[datetime, str, int, int]]:
    async with unit_of_work() as db:
        rows = (
            await db.execute(
                select(CreditGrant)
                .where(CreditGrant.user_id == user_id, CreditGrant.kind == "monthly")
                .order_by(CreditGrant.seq)
            )
        ).scalars()
        return [(g.period_start, g.plan, g.credits, g.capped_credits) for g in rows]


def month_start(at: datetime) -> datetime:
    return at.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def test_free_months_after_a_paid_plan_add_no_grants(client, email):
    await signup(client, email, plan="starter")
    user_id = await user_id_of(client)
    assert (await credits_of(client))["balance"] == 2_000
    async with unit_of_work() as db:
        await account_subscriptions.update(db, user_id, {"status": "expired"})
    await idle(user_id, 3)

    view = await credits_of(client)
    assert (view["balance"], view["grantedThisMonth"], view["monthlyGrant"]) == (2_000, 0, 0)
    grants = await monthly_grants(user_id)
    assert [(g[1], g[2]) for g in grants] == [("starter", 2_000)]


async def test_idle_paid_months_are_backfilled_on_next_use(client, email):
    await signup(client, email, plan="growth", period="yearly")
    user_id = await user_id_of(client)
    async with unit_of_work() as db:
        start = datetime.now(UTC) - timedelta(days=75)
        await subscription_service.grant(
            db, user_id, "growth", "yearly", start, start + timedelta(days=365)
        )
        await db.execute(text("delete from credit_grants where user_id = :u"), {"u": user_id})
        await credit_grants.insert(
            db,
            user_id,
            {
                "kind": "monthly",
                "ref": f"monthly:{start.isoformat()}",
                "credits": 6_250,
                "capped_credits": 0,
                "plan": "growth",
                "period_start": start,
            },
        )
        await account_subscriptions.update(
            db,
            user_id,
            {
                "plan_credits_micros": 6_250 * MICROS_PER_CREDIT,
                "extra_credits_micros": 0,
                "settled_usage_micros": await credits.total_usage(db, user_id),
            },
        )

    await ThingFacade([StableAdapter(cost=30_000)]).get(Caller(user_id=user_id), uuid.uuid4().hex)
    view = await credits_of(client)
    assert view["planCredits"] == 18_750 - 3
    grants = await monthly_grants(user_id)
    assert [(g[0], g[1], g[2], g[3]) for g in grants] == [
        (start, "growth", 6_250, 0),
        (add_months(start, 1), "growth", 6_250, 0),
        (add_months(start, 2), "growth", 6_250, 0),
    ]


async def test_backfilled_paid_months_respect_a_full_cap(client, email):
    await signup(client, email, plan="growth", period="yearly")
    user_id = await user_id_of(client)
    async with unit_of_work() as db:
        start = datetime.now(UTC) - timedelta(days=75)
        await subscription_service.grant(
            db, user_id, "growth", "yearly", start, start + timedelta(days=365)
        )
        await db.execute(text("delete from credit_grants where user_id = :u"), {"u": user_id})
        await credit_grants.insert(
            db,
            user_id,
            {
                "kind": "monthly",
                "ref": f"monthly:{start.isoformat()}",
                "credits": 6_250,
                "capped_credits": 0,
                "plan": "growth",
                "period_start": start,
            },
        )
        await account_subscriptions.update(
            db,
            user_id,
            {
                "plan_credits_micros": 18_750 * MICROS_PER_CREDIT,
                "settled_usage_micros": await credits.total_usage(db, user_id),
            },
        )
    view = await credits_of(client)
    assert view["planCredits"] == 18_750
    grants = await monthly_grants(user_id)
    assert [g[1:] for g in grants[1:]] == [("growth", 0, 6_250), ("growth", 0, 6_250)]


def test_a_free_gap_before_a_new_subscription_is_backfilled_as_free():
    last = datetime(2026, 8, 1, tzinfo=UTC)
    paid = record(datetime(2026, 10, 20, tzinfo=UTC), plan="growth")
    now = datetime(2026, 11, 25, tzinfo=UTC)
    periods = [(start, p.key) for start, p in monthly_periods(paid, last, now)]
    assert periods == [
        (datetime(2026, 9, 1, tzinfo=UTC), "free"),
        (datetime(2026, 10, 1, tzinfo=UTC), "free"),
        (datetime(2026, 10, 20, tzinfo=UTC), "growth"),
        (datetime(2026, 11, 20, tzinfo=UTC), "growth"),
    ]
    assert monthly_periods(paid, datetime(2026, 11, 20, tzinfo=UTC), now) == [
        (datetime(2026, 11, 20, tzinfo=UTC), PLANS_BY_KEY["growth"])
    ]
    assert monthly_periods(None, None, now) == [
        (datetime(2026, 11, 1, tzinfo=UTC), PLANS_BY_KEY["free"])
    ]


async def test_credit_packs_are_not_sold_on_free(client, email, fake_dodo):
    calls, _ = fake_dodo
    await signup(client, email, plan="free")
    assert (await current_plan(client))["creditPack"]["available"] is False
    r = await client.post("/api/v1/plan/credits/checkout", json={"quantity": 1})
    assert r.status_code == 402
    assert r.json()["error"]["message"] == PACKS_NEED_A_PLAN
    assert not [c for c in calls if c[0] == "pack_checkout"]


async def test_credit_packs_need_a_pack_product(client, email, dodo_config, monkeypatch):
    monkeypatch.setattr(settings, "dodo_payments_credit_pack_product_id", "")
    await signup(client, email, plan="free")
    r = await client.post("/api/v1/plan/credits/checkout", json={"quantity": 1})
    assert r.status_code == 503


async def test_free_accounts_get_one_time_credits_that_unlock_ai_until_spent(
    client, email, monkeypatch
):
    monkeypatch.setattr(settings, "plan_free_trial_credits", 100)
    await signup(client, email, plan="free")
    me = (await client.get("/api/auth/me")).json()["data"]
    assert me["plan"] == "free"
    assert me["ai"] is True
    assert "seo" in me["desks"]

    plan = await current_plan(client)
    assert plan["credits"]["extraCredits"] == 100
    assert plan["credits"]["balance"] == 100

    me = (await client.get("/api/auth/me")).json()["data"]
    plan = await current_plan(client)
    assert plan["credits"]["extraCredits"] == 100
    async with unit_of_work() as db:
        trials = await db.scalar(
            text("select count(*) from credit_grants where user_id = :u and kind = 'trial'"),
            {"u": me["id"]},
        )
    assert trials == 1

    async with unit_of_work() as db:
        await db.execute(
            text(
                "update account_subscriptions set extra_credits_micros = 0,"
                " plan_credits_micros = 0 where user_id = :u"
            ),
            {"u": me["id"]},
        )
    me = (await client.get("/api/auth/me")).json()["data"]
    assert me["ai"] is False
    assert sorted(me["desks"]) == ["content", "technical-seo"]
