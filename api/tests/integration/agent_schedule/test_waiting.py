import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from src.agent_runner import background
from src.agent_schedule.constants import COMPETITORS, SEARCH_INPUTS
from src.agent_schedule.repository import site_agent_runs
from src.agent_schedule.schemas import RunChanges
from src.agent_schedule.service import agent_schedule_service
from src.agent_schedule.waiting.service import waiting_service
from src.connected_apps import composio
from src.connected_apps.catalog import INITIATED, SOURCES, TWITTER
from src.connected_apps.catalog import SEARCH_CONSOLE as GSC_TOOLKIT
from src.connected_apps.catalog import SOCIAL as SOCIAL_GROUP
from src.connected_apps.repository import connected_apps
from src.connected_apps.service import connected_app_service
from src.core.database import unit_of_work
from src.providers.registry import Caller
from src.seo.site_seo import service as site_seo_module
from src.seo.site_seo.competitor_repository import site_competitors
from src.seo.site_seo.service import site_seo_service
from tests.conftest import signup
from tests.integration.agent_schedule.test_agent_schedule import (
    headers,
    new_site,
    owner_of,
    run_now,
)
from tests.integration.plan_helpers import set_balance

COMPETITOR_AGENTS = {"competitor-gaps", "link-opportunities"}


async def runs_of(site_id: str, keys: set[str]) -> list:
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site_id, None, 100, 0)
    return [r for r in runs if r.agent_key in keys]


async def queued_keys(site_id: str) -> set[str]:
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site_id, ["queued"], 100, 0)
    return {r.agent_key for r in runs}


async def wait_for_competitors(client, site) -> dict[str, str]:
    for key in sorted(COMPETITOR_AGENTS):
        held = await run_now(client, site, key)
        assert held.status == "waiting"
        assert held.skip_reason == "needs_competitors"
    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert sorted(r.status for r in runs) == ["waiting", "waiting"]
    return {r.agent_key: r.id for r in runs}


async def finish_everything_else(site_id: str) -> None:
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site_id, ["queued"], 100, 0)
        for run in runs:
            await site_agent_runs.update(
                db, run.id, RunChanges(status="done", finished_at=datetime.now(UTC))
            )


async def execute_now(run_id: str) -> RunChanges:
    async with unit_of_work() as db:
        await site_agent_runs.update(
            db, run_id, RunChanges(status="running", started_at=datetime.now(UTC))
        )
        run = await site_agent_runs.get(db, run_id)
    return await background.execute(run)


async def add_competitor(user_id: str, site, monkeypatch) -> None:
    async def no_ranks(caller, domains):
        return {}

    monkeypatch.setattr(site_seo_module.seo_data, "domain_ranks", no_ranks)
    async with unit_of_work() as db:
        await site_seo_service.add_competitors(
            db,
            Caller(user_id=user_id, site_id=site["id"]),
            user_id,
            site["id"],
            site["domain"],
            ["rival.com"],
        )


async def test_adding_a_competitor_queues_the_same_waiting_runs(client, email, monkeypatch):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    waiting = await wait_for_competitors(client, site)

    await add_competitor(user_id, site, monkeypatch)

    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert {r.agent_key: r.id for r in runs} == waiting
    assert all(r.status == "queued" for r in runs)
    assert all(r.skip_reason is None and r.finished_at is None for r in runs)

    async with unit_of_work() as db:
        again = await waiting_service.wake_waiting(db, user_id, site["id"], [COMPETITORS])
        await agent_schedule_service.plan_queue(db)
    assert again == 0
    assert len(await runs_of(site["id"], COMPETITOR_AGENTS)) == 2
    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "competitor-gaps"}, headers=headers(site)
    )
    assert r.status_code == 409


async def test_a_missing_input_keeps_one_waiting_run_through_ticks_and_wakes(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    waiting = await wait_for_competitors(client, site)

    for _ in range(3):
        async with unit_of_work() as db:
            await agent_schedule_service.plan_queue(db)
            assert await waiting_service.wake_waiting(db, user_id, site["id"], [COMPETITORS]) == 0
        await finish_everything_else(site["id"])
    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert {r.agent_key: r.id for r in runs} == waiting
    assert all(r.status == "waiting" for r in runs)

    async with unit_of_work() as db:
        await site_competitors.add_many(db, user_id, site["id"], {"rival.com": 40})
        await agent_schedule_service.plan_queue(db)
    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert {r.agent_key: r.id for r in runs} == waiting
    assert all(r.status == "queued" for r in runs)


async def test_a_waiting_run_is_never_due_on_cadence(client, email):
    site = await new_site(client, email)
    waiting = await wait_for_competitors(client, site)
    async with unit_of_work() as db:
        for run_id in waiting.values():
            await db.execute(
                text(
                    "update site_agent_runs set created_at = now() - interval '400 days',"
                    " finished_at = now() - interval '400 days' where id = :id"
                ),
                {"id": run_id},
            )
        await agent_schedule_service.plan_queue(db)
    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert sorted(r.id for r in runs) == sorted(waiting.values())
    assert all(r.status == "waiting" for r in runs)


async def test_run_now_on_a_waiting_run_queues_that_run(client, email):
    site = await new_site(client, email)
    waiting = await wait_for_competitors(client, site)

    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "competitor-gaps"}, headers=headers(site)
    )
    assert r.status_code == 201, r.text
    assert r.json()["data"]["id"] == waiting["competitor-gaps"]
    assert r.json()["data"]["status"] == "queued"
    assert r.json()["data"]["skipReason"] is None

    held = await execute_now(waiting["competitor-gaps"])
    assert (held.status, held.skip_reason) == ("waiting", "needs_competitors")
    runs = await runs_of(site["id"], {"competitor-gaps"})
    assert [(r.id, r.status) for r in runs] == [(waiting["competitor-gaps"], "waiting")]


async def test_a_new_reason_on_the_next_attempt_keeps_the_run_waiting(client, email, monkeypatch):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    waiting = await wait_for_competitors(client, site)
    await set_balance(user_id, 0)

    await add_competitor(user_id, site, monkeypatch)
    assert {r.status for r in await runs_of(site["id"], COMPETITOR_AGENTS)} == {"queued"}

    held = await execute_now(waiting["competitor-gaps"])
    assert (held.status, held.skip_reason) == ("waiting", "no_credits")
    runs = await runs_of(site["id"], {"competitor-gaps"})
    assert [(r.id, r.status) for r in runs] == [(waiting["competitor-gaps"], "waiting")]


async def test_a_ready_input_outside_the_plan_waits_for_the_plan(client, email):
    await signup(client, email, plan="free")
    r = await client.post(
        "/api/v1/sites",
        json={"markets": ["US"], "domain": f"free-{uuid.uuid4().hex[:8]}.com", "name": "Free"},
    )
    assert r.status_code == 201, r.text
    site = r.json()["data"]
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        run = await site_agent_runs.create(db, user_id, site["id"], "competitor-gaps", 1)
        await site_agent_runs.update(
            db,
            run.id,
            RunChanges(
                status="waiting", skip_reason="needs_competitors", finished_at=datetime.now(UTC)
            ),
        )
        await site_competitors.add_many(db, user_id, site["id"], {"rival.com": 40})
        assert await waiting_service.wake_waiting(db, user_id, site["id"], [COMPETITORS]) == 0
        await agent_schedule_service.plan_queue(db)
    runs = await runs_of(site["id"], {"competitor-gaps"})
    assert [(r.id, r.status, r.skip_reason) for r in runs] == [(run.id, "waiting", "subscription")]


async def test_a_desk_turned_off_keeps_its_waiting_run_until_it_is_back_on(
    client, email, monkeypatch
):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    waiting = await wait_for_competitors(client, site)
    r = await client.put("/api/v1/site/desks/seo", json={"enabled": False}, headers=headers(site))
    assert r.status_code == 200, r.text

    await add_competitor(user_id, site, monkeypatch)
    by_key = {r.agent_key: r for r in await runs_of(site["id"], COMPETITOR_AGENTS)}
    seo_key = "competitor-gaps"
    assert by_key[seo_key].status == "waiting"

    r = await client.put("/api/v1/site/desks/seo", json={"enabled": True}, headers=headers(site))
    assert r.status_code == 200, r.text
    async with unit_of_work() as db:
        await agent_schedule_service.plan_queue(db)
    by_key = {r.agent_key: r for r in await runs_of(site["id"], COMPETITOR_AGENTS)}
    assert by_key[seo_key].id == waiting[seo_key]
    assert by_key[seo_key].status == "queued"


async def test_one_open_run_per_site_and_agent_is_enforced(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    waiting = await wait_for_competitors(client, site)
    async with unit_of_work() as db:
        assert await site_agent_runs.create(db, user_id, site["id"], "competitor-gaps", 1) is None
    with pytest.raises(IntegrityError):
        async with unit_of_work() as db:
            await db.execute(
                text(
                    "insert into site_agent_runs (id, user_id, site_id, agent_key,"
                    " definition_version, status) values (:id, :u, :s, 'competitor-gaps', 1,"
                    " 'waiting')"
                ),
                {"id": f"arun_{uuid.uuid4().hex[:10]}", "u": user_id, "s": site["id"]},
            )
    runs = await runs_of(site["id"], {"competitor-gaps"})
    assert [r.id for r in runs] == [waiting["competitor-gaps"]]


async def test_nothing_new_keeps_its_cadence(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        await site_competitors.add_many(db, user_id, site["id"], {"rival.com": 40})
        run = await site_agent_runs.create(db, user_id, site["id"], "competitor-gaps", 1)
        await site_agent_runs.update(
            db,
            run.id,
            RunChanges(status="skipped", skip_reason="nothing_new", finished_at=datetime.now(UTC)),
        )
        await agent_schedule_service.plan_queue(db)
    assert "competitor-gaps" not in await queued_keys(site["id"])

    async with unit_of_work() as db:
        await site_agent_runs.update(
            db, run.id, RunChanges(finished_at=datetime.now(UTC) - timedelta(days=60))
        )
        await agent_schedule_service.plan_queue(db)
    runs = await runs_of(site["id"], {"competitor-gaps"})
    assert sorted(r.status for r in runs) == ["queued", "skipped"]


async def test_an_activated_connection_queues_the_agents_waiting_for_it(client, email, monkeypatch):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    held = await run_now(client, site, "social-post-impact")
    assert (held.status, held.skip_reason) == ("waiting", "needs_social")
    [waiting] = await runs_of(site["id"], {"social-post-impact"})
    account_id = f"ca_{uuid.uuid4().hex[:10]}"
    async with unit_of_work() as db:
        await connected_apps.create(
            db, user_id, site["id"], SOCIAL_GROUP.name, TWITTER, account_id, INITIATED
        )

    async def accounts(ids):
        return [{"id": i, "status": "ACTIVE"} for i in ids]

    monkeypatch.setattr(composio, "connected_accounts", accounts)
    async with unit_of_work() as db:
        await connected_app_service.overview(db, user_id, site["id"])

    runs = await runs_of(site["id"], {"social-post-impact"})
    assert [(r.id, r.status) for r in runs] == [(waiting.id, "queued")]


async def test_search_console_agents_wait_for_the_first_synced_day(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    held = await run_now(client, site, "striking-distance")
    assert (held.status, held.skip_reason) == ("waiting", "needs_search_console")
    async with unit_of_work() as db:
        await connected_apps.create(
            db,
            user_id,
            site["id"],
            SOURCES.name,
            GSC_TOOLKIT,
            f"ca_{uuid.uuid4().hex[:8]}",
            "ACTIVE",
        )
        assert await waiting_service.wake_waiting(db, user_id, site["id"], SEARCH_INPUTS) == 0
    assert "striking-distance" not in await queued_keys(site["id"])

    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into site_search_daily (id, user_id, site_id, day, query, page,"
                " device, country, clicks, impressions, position) values"
                " (:id, :u, :s, :d, 'pricing', :p, 'DESKTOP', 'usa', 1, 20, 9)"
            ),
            {
                "id": f"ssd_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "d": (datetime.now(UTC) - timedelta(days=3)).date(),
                "p": f"https://{site['domain']}/",
            },
        )
        await waiting_service.wake_waiting(db, user_id, site["id"], SEARCH_INPUTS)
    runs = await runs_of(site["id"], {"striking-distance"})
    assert [r.status for r in runs] == ["queued"]
