import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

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
from tests.integration.agent_schedule.test_agent_schedule import (
    headers,
    new_site,
    owner_of,
    run_now,
)

COMPETITOR_AGENTS = {"competitor-gaps", "link-opportunities"}


async def runs_of(site_id: str, keys: set[str]) -> list:
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site_id, None, 100, 0)
    return [r for r in runs if r.agent_key in keys]


async def queued_keys(site_id: str) -> set[str]:
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site_id, ["queued"], 100, 0)
    return {r.agent_key for r in runs}


async def skip_for_competitors(client, site) -> None:
    for key in sorted(COMPETITOR_AGENTS):
        skipped = await run_now(client, site, key)
        assert skipped.status == "skipped"
        assert skipped.skip_reason == "needs_competitors"


async def finish_everything_else(site_id: str) -> None:
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site_id, ["queued"], 100, 0)
        for run in runs:
            await site_agent_runs.update(
                db, run.id, RunChanges(status="done", finished_at=datetime.now(UTC))
            )


async def test_adding_a_competitor_queues_the_agents_waiting_for_one(client, email, monkeypatch):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    await skip_for_competitors(client, site)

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

    assert await queued_keys(site["id"]) == COMPETITOR_AGENTS

    async with unit_of_work() as db:
        again = await waiting_service.wake_waiting(db, user_id, site["id"], [COMPETITORS])
    assert again == 0
    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert sorted(r.status for r in runs) == ["queued", "queued", "skipped", "skipped"]
    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "competitor-gaps"}, headers=headers(site)
    )
    assert r.status_code == 409


async def test_a_missing_input_adds_no_run_on_any_tick(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    await skip_for_competitors(client, site)

    for _ in range(3):
        async with unit_of_work() as db:
            await agent_schedule_service.plan_queue(db)
        await finish_everything_else(site["id"])
    runs = await runs_of(site["id"], COMPETITOR_AGENTS)
    assert [r.status for r in runs] == ["skipped", "skipped"]

    async with unit_of_work() as db:
        await site_competitors.add_many(db, user_id, site["id"], {"rival.com": 40})
        await agent_schedule_service.plan_queue(db)
    assert COMPETITOR_AGENTS <= await queued_keys(site["id"])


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


async def test_an_activated_connection_queues_the_agents_waiting_for_it(client, email, monkeypatch):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    skipped = await run_now(client, site, "social-post-impact")
    assert skipped.skip_reason == "needs_social"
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

    assert "social-post-impact" in await queued_keys(site["id"])


async def test_search_console_agents_wait_for_the_first_synced_day(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    skipped = await run_now(client, site, "striking-distance")
    assert skipped.skip_reason == "needs_search_console"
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
    assert "striking-distance" in await queued_keys(site["id"])
