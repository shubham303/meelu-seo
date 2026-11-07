from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from src.core.database import unit_of_work
from src.credits import pricing
from src.credits.billing import account_billing_service
from tests.conftest import signup


async def add_site(client, domain="example.com", name="Example"):
    r = await client.post("/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": name})
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def balance_usd(client):
    r = await client.get("/api/v1/credits")
    assert r.status_code == 200, r.text
    return r.json()["data"]["balanceUsd"]


async def set_balance(user_id, usd):
    async with unit_of_work() as db:
        await db.execute(
            text("UPDATE credit_account SET balance_micros = :m WHERE user_id = :u"),
            {"m": round(usd * 1_000_000), "u": user_id},
        )


async def make_due(user_id, hours=1):
    async with unit_of_work() as db:
        await db.execute(
            text("UPDATE credit_account SET next_charge_at = :t WHERE user_id = :u"),
            {"t": datetime.now(UTC) - timedelta(hours=hours), "u": user_id},
        )


async def end_trial(user_id):
    async with unit_of_work() as db:
        await db.execute(
            text("UPDATE \"user\" SET created_at = now() - interval '2 days' WHERE id = :u"),
            {"u": user_id},
        )


async def make_operator(user_id):
    async with unit_of_work() as db:
        await db.execute(
            text('UPDATE "user" SET is_superuser = true WHERE id = :u'), {"u": user_id}
        )


async def user_id_of(client):
    r = await client.get("/api/auth/me")
    return r.json()["data"]["id"]


async def billing_state(client):
    r = await client.get("/api/v1/credits/billing")
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def site_day_lines(client):
    r = await client.get("/api/v1/credits/ledger?page_size=100")
    assert r.status_code == 200, r.text
    return [(e["note"], e["deltaUsd"]) for e in r.json()["data"] if e["kind"] == "site_day"]


async def statuses(client):
    r = await client.get("/api/v1/sites")
    assert r.status_code == 200, r.text
    return {s["domain"]: s["status"] for s in r.json()["data"]}


async def overdraw(user_id, balance_usd_before, cost_usd):
    from src.credits.service import credit_service

    await set_balance(user_id, balance_usd_before)
    async with unit_of_work() as db:
        await credit_service.charge_vendor_call(
            db, user_id, "seo_data", "test", round(cost_usd * 1_000_000), None
        )


async def grant(client, usd):
    r = await client.post("/api/v1/credits/grant", json={"amountUsd": usd})
    assert r.status_code == 200, r.text
    return r.json()["data"]["balanceUsd"]


def test_the_day_price_follows_the_volume_tiers():
    prices = {n: pricing.account_day_micros(n, False) for n in (0, 1, 2, 3, 10, 11, 20)}
    assert prices == {
        0: 0,
        1: 500_000,
        2: 600_000,
        3: 900_000,
        10: 3_000_000,
        11: 2_200_000,
        20: 4_000_000,
    }
    assert [pricing.per_site_day_micros(n) for n in (1, 2, 10, 11)] == [
        500_000,
        300_000,
        300_000,
        200_000,
    ]


def test_the_trial_makes_one_website_free_at_the_tier_price():
    assert pricing.account_day_micros(1, True) == 0
    assert pricing.account_day_micros(2, True) == 300_000
    assert pricing.account_day_micros(3, True) == 600_000
    assert pricing.account_day_micros(11, True) == 2_000_000


async def test_an_empty_account_reports_no_bill(client, email):
    await signup(client, email)
    state = await billing_state(client)
    assert state == {"status": "active", "websites": 0, "dailyPriceMicros": 0}


async def test_the_first_website_charges_the_full_day(client, email):
    await signup(client, email)
    before = await balance_usd(client)

    site = await add_site(client)

    assert site["status"] == "active"
    assert await balance_usd(client) == pytest.approx(before - 0.5)
    assert await site_day_lines(client) == [("1 website · one day", pytest.approx(-0.5))]

    state = await billing_state(client)
    assert state["status"] == "active"
    assert state["websites"] == 1
    assert state["dailyPriceMicros"] == 500_000
    next_charge = datetime.fromisoformat(state["nextChargeAt"].replace("Z", "+00:00"))
    assert abs(next_charge - (datetime.now(UTC) + timedelta(hours=24))) < timedelta(minutes=1)

    async with unit_of_work() as db:
        triggers = (
            (
                await db.execute(
                    text("SELECT trigger FROM site_crawl_jobs WHERE site_id = :s"),
                    {"s": site["id"]},
                )
            )
            .scalars()
            .all()
        )
    assert list(triggers) == ["site_added"]


async def test_a_website_added_mid_period_charges_only_the_difference(client, email):
    await signup(client, email)
    start = await balance_usd(client)

    await add_site(client, "one.com", "One")
    await add_site(client, "two.com", "Two")
    assert await balance_usd(client) == pytest.approx(start - 0.6)
    await add_site(client, "three.com", "Three")
    assert await balance_usd(client) == pytest.approx(start - 0.9)

    assert await site_day_lines(client) == [
        ("three.com · added for the rest of today", pytest.approx(-0.3)),
        ("two.com · added for the rest of today", pytest.approx(-0.1)),
        ("1 website · one day", pytest.approx(-0.5)),
    ]
    state = await billing_state(client)
    assert state["websites"] == 3
    assert state["dailyPriceMicros"] == 900_000


async def test_the_eleventh_website_costs_nothing_extra_today(client, email):
    await signup(client, email, credits=10)

    for i in range(10):
        await add_site(client, f"tier{i}.com", f"Tier {i}")
    assert await balance_usd(client) == pytest.approx(10 - 3.0)

    eleventh = await add_site(client, "tier10.com", "Tier 10")
    assert eleventh["status"] == "active"
    assert await balance_usd(client) == pytest.approx(10 - 3.0)
    assert not [n for n, _ in await site_day_lines(client) if n.startswith("tier10.com")]
    assert (await billing_state(client))["dailyPriceMicros"] == 2_200_000


async def test_the_sweep_charges_the_account_once_per_period(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    for domain in ("one.com", "two.com", "three.com"):
        await add_site(client, domain, domain)
    after_adding = await balance_usd(client)

    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(after_adding)

    await make_due(user_id)
    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(after_adding - 0.9)
    assert (await site_day_lines(client))[0] == ("3 websites · one day", pytest.approx(-0.9))

    next_charge = datetime.fromisoformat(
        (await billing_state(client))["nextChargeAt"].replace("Z", "+00:00")
    )
    assert next_charge > datetime.now(UTC) + timedelta(hours=23)

    async with unit_of_work() as db:
        counts = dict(
            (
                await db.execute(
                    text("SELECT domain, charge_count FROM site_billing WHERE user_id = :u"),
                    {"u": user_id},
                )
            ).all()
        )
    assert counts == {"one.com": 2, "two.com": 2, "three.com": 2}

    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(after_adding - 0.9)


async def test_an_unpaid_day_pauses_every_website_together(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await add_site(client, "two.com", "Two")

    await set_balance(user_id, 0.5)
    await make_due(user_id)
    await account_billing_service.sweep()

    assert await balance_usd(client) == pytest.approx(0.5)
    assert await statuses(client) == {"one.com": "disabled", "two.com": "disabled"}
    sites = (await client.get("/api/v1/sites")).json()["data"]
    assert all(s["pausedAt"] is not None for s in sites)
    assert (await billing_state(client))["status"] == "paused"


async def test_pause_time_survives_later_sweeps(client, email):
    await signup(client, email)
    site = await add_site(client)
    user_id = await user_id_of(client)

    await set_balance(user_id, 0)
    await make_due(user_id)
    await account_billing_service.sweep()
    first = (await client.get(f"/api/v1/sites/{site['id']}")).json()["data"]["pausedAt"]

    await account_billing_service.sweep()
    again = (await client.get(f"/api/v1/sites/{site['id']}")).json()["data"]["pausedAt"]
    assert first is not None
    assert again == first


async def test_a_top_up_on_a_due_account_charges_the_day_and_resumes_everything(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await add_site(client, "two.com", "Two")
    await set_balance(user_id, 0.5)
    await make_due(user_id)
    await account_billing_service.sweep()

    await make_operator(user_id)
    assert await grant(client, 1) == pytest.approx(0.9)

    assert await statuses(client) == {"one.com": "active", "two.com": "active"}
    sites = (await client.get("/api/v1/sites")).json()["data"]
    assert all(s.get("pausedAt") is None for s in sites)
    assert (await site_day_lines(client))[0] == ("2 websites · one day", pytest.approx(-0.6))
    state = await billing_state(client)
    assert state["status"] == "active"
    next_charge = datetime.fromisoformat(state["nextChargeAt"].replace("Z", "+00:00"))
    assert next_charge > datetime.now(UTC) + timedelta(hours=23)

    site_id = (await client.get("/api/v1/sites")).json()["data"][0]["id"]
    r = await client.get("/api/v1/site/pages", headers={"x-meelu-site": site_id})
    assert r.status_code == 200, r.text
    r = await client.post("/api/v1/notes", json={}, headers={"x-meelu-site": site_id})
    assert r.status_code != 402, r.text
    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(0.9)


async def test_a_top_up_short_of_a_day_keeps_everything_paused(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await add_site(client, "two.com", "Two")
    await set_balance(user_id, 0)
    await make_due(user_id)
    await account_billing_service.sweep()

    await make_operator(user_id)
    assert await grant(client, 0.5) == pytest.approx(0.5)
    assert await statuses(client) == {"one.com": "disabled", "two.com": "disabled"}
    assert (await billing_state(client))["status"] == "paused"


async def test_overdrawing_pauses_every_website_and_a_top_up_resumes_without_a_charge(
    client, email
):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await add_site(client, "two.com", "Two")
    lines_before = await site_day_lines(client)

    await overdraw(user_id, 0.25, 0.5)
    assert await statuses(client) == {"one.com": "disabled", "two.com": "disabled"}
    assert (await billing_state(client))["status"] == "paused"

    await make_operator(user_id)
    assert await grant(client, 0.1) == pytest.approx(-0.15)
    assert await statuses(client) == {"one.com": "disabled", "two.com": "disabled"}

    assert await grant(client, 1) == pytest.approx(0.85)
    assert await statuses(client) == {"one.com": "active", "two.com": "active"}
    assert await site_day_lines(client) == lines_before


async def test_the_first_website_is_refused_without_credits_for_the_day(client, email):
    await signup(client, email, credits=0.4)

    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "example.com", "name": "Example"}
    )
    assert r.status_code == 402, r.text

    assert await statuses(client) == {}
    assert await balance_usd(client) == pytest.approx(0.4)
    assert await site_day_lines(client) == []
    assert (await billing_state(client)).get("nextChargeAt") is None


async def test_a_website_is_refused_when_the_difference_cannot_be_paid(client, email):
    await signup(client, email, credits=0.55)
    await add_site(client, "one.com", "One")

    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "two.com", "name": "Two"}
    )
    assert r.status_code == 402, r.text

    assert await statuses(client) == {"one.com": "active"}
    assert await balance_usd(client) == pytest.approx(0.05)


async def test_a_website_added_when_the_day_is_due_charges_the_full_day(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await make_due(user_id)

    await add_site(client, "two.com", "Two")

    assert await balance_usd(client) == pytest.approx(5 - 0.5 - 0.6)
    assert (await site_day_lines(client))[0] == ("2 websites · one day", pytest.approx(-0.6))
    next_charge = datetime.fromisoformat(
        (await billing_state(client))["nextChargeAt"].replace("Z", "+00:00")
    )
    assert next_charge > datetime.now(UTC) + timedelta(hours=23)


async def test_a_website_added_when_the_day_is_due_and_unpaid_is_refused(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await set_balance(user_id, 0.55)
    await make_due(user_id)

    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "two.com", "name": "Two"}
    )
    assert r.status_code == 402, r.text

    assert set(await statuses(client)) == {"one.com"}
    assert await balance_usd(client) == pytest.approx(0.55)


async def test_a_website_cannot_be_added_free_while_paused(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await overdraw(user_id, 0.1, 0.2)
    balance = await balance_usd(client)

    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "two.com", "name": "Two"}
    )

    assert r.status_code == 402, r.text
    assert await balance_usd(client) == pytest.approx(balance)
    assert await statuses(client) == {"one.com": "disabled"}


async def test_one_website_is_free_during_the_trial(client, email):
    await signup(client, email, credits=0, trial=True)
    user_id = await user_id_of(client)

    first = await add_site(client, "first.com", "First")
    assert first["status"] == "active"
    assert await balance_usd(client) == 0
    assert (await billing_state(client))["dailyPriceMicros"] == 0

    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "second.com", "name": "Second"}
    )
    assert r.status_code == 402, r.text

    await make_due(user_id)
    await account_billing_service.sweep()
    assert await statuses(client) == {"first.com": "active"}
    assert await balance_usd(client) == 0

    await end_trial(user_id)
    await make_due(user_id)
    await account_billing_service.sweep()
    assert await statuses(client) == {"first.com": "disabled"}


async def test_a_second_website_during_the_trial_costs_the_tier_price(client, email):
    await signup(client, email, credits=1, trial=True)

    await add_site(client, "first.com", "First")
    await add_site(client, "second.com", "Second")

    assert await balance_usd(client) == pytest.approx(0.7)
    assert (await billing_state(client))["dailyPriceMicros"] == 300_000


async def test_an_account_with_no_websites_left_stops_billing(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    site = await add_site(client)
    r = await client.delete(f"/api/v1/sites/{site['id']}")
    assert r.status_code == 200, r.text
    after_delete = await balance_usd(client)

    await make_due(user_id)
    await account_billing_service.sweep()

    assert await balance_usd(client) == pytest.approx(after_delete)
    assert (await billing_state(client)).get("nextChargeAt") is None


async def test_vendor_calls_need_the_minimum_balance(client, email):
    from src.credits.service import InsufficientCreditsError, credit_service

    await signup(client, email)
    user_id = await user_id_of(client)

    await set_balance(user_id, 0.19)
    async with unit_of_work() as db:
        with pytest.raises(InsufficientCreditsError) as caught:
            await credit_service.require_balance(db, user_id)
    assert caught.value.floor_micros == 200_000
    assert "minimum" in str(caught.value)

    await set_balance(user_id, 0.2)
    async with unit_of_work() as db:
        assert await credit_service.require_balance(db, user_id) == 200_000


async def test_paid_calls_need_credits_during_the_trial(client, email):
    from src.credits.service import InsufficientCreditsError, credit_service

    await signup(client, email, credits=0, trial=True)
    user_id = await user_id_of(client)

    async with unit_of_work() as db:
        with pytest.raises(InsufficientCreditsError) as caught:
            await credit_service.require_balance(db, user_id)
    assert "Connections" in str(caught.value)
