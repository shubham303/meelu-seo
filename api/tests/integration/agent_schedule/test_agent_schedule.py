import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from src.agent_runner import background
from src.agent_schedule.checks import CHECKS, CheckContext
from src.agent_schedule.constants import DESKS
from src.agent_schedule.definitions import SEED
from src.agent_schedule.repository import site_agent_runs
from src.agent_schedule.schemas import RunChanges
from src.agent_schedule.service import agent_schedule_service
from src.core.database import unit_of_work
from tests.conftest import signup


async def new_site(client, email):
    await signup(client, email)
    domain = f"shop-{uuid.uuid4().hex[:8]}.com"
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": "Shop"}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


def headers(site):
    return {"x-meelu-site": site["id"]}


async def owner_of(site_id: str) -> str:
    async with unit_of_work() as db:
        return (
            await db.execute(text("select user_id from site where id = :s"), {"s": site_id})
        ).scalar_one()


async def run_now(client, site, key):
    r = await client.post("/api/v1/site/agent-runs", json={"agentKey": key}, headers=headers(site))
    assert r.status_code == 201, r.text
    run_id = r.json()["data"]["id"]
    async with unit_of_work() as db:
        await site_agent_runs.update(
            db, run_id, RunChanges(status="running", started_at=datetime.now(UTC))
        )
        run = await site_agent_runs.get(db, run_id)
    return await background.execute(run)


async def test_desks_list_and_toggle(client, email):
    site = await new_site(client, email)

    r = await client.get("/api/v1/site/desks", headers=headers(site))
    assert r.status_code == 200, r.text
    desks = r.json()["data"]
    assert [d["desk"] for d in desks] == list(DESKS)
    assert all(d["enabled"] for d in desks)
    seo = next(d for d in desks if d["desk"] == "seo")
    striking = next(a for a in seo["agents"] if a["key"] == "striking-distance")
    assert striking["everyDays"] == 3
    assert striking["needs"] == ["search_console"]
    assert striking["missing"] == ["search_console"]
    assert striking["lastRun"] is None
    assert next(d for d in desks if d["desk"] == "social")["agents"] == []
    assert sum(len(d["agents"]) for d in desks) == len(SEED)

    r = await client.put("/api/v1/site/desks/seo", json={"enabled": False}, headers=headers(site))
    assert r.status_code == 200, r.text
    assert r.json()["data"]["desk"] == "seo"
    assert r.json()["data"]["enabled"] is False

    r = await client.put(
        "/api/v1/site/desks", json={"desks": ["analytics", "local-seo"]}, headers=headers(site)
    )
    assert r.status_code == 200, r.text
    on = {d["desk"] for d in r.json()["data"] if d["enabled"]}
    assert on == {"analytics", "local-seo"}

    r = await client.put("/api/v1/site/desks/nope", json={"enabled": True}, headers=headers(site))
    assert r.status_code == 404
    r = await client.put("/api/v1/site/desks", json={"desks": ["nope"]}, headers=headers(site))
    assert r.status_code == 400


async def test_agent_runs_queue_and_list(client, email):
    site = await new_site(client, email)

    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "striking-distance"}, headers=headers(site)
    )
    assert r.status_code == 201, r.text
    run = r.json()["data"]
    assert run["status"] == "queued"
    assert run["agentKey"] == "striking-distance"
    assert run["definitionVersion"] == 1
    assert run["summary"] is None

    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "striking-distance"}, headers=headers(site)
    )
    assert r.status_code == 409
    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "nope"}, headers=headers(site)
    )
    assert r.status_code == 404

    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "site-audit"}, headers=headers(site)
    )
    assert r.status_code == 201

    r = await client.get("/api/v1/site/agent-runs", headers=headers(site))
    assert r.status_code == 200, r.text
    body = r.json()
    assert [x["agentKey"] for x in body["data"]] == ["site-audit", "striking-distance"]
    assert body["pagination"] == {"total": 2, "limit": 20, "offset": 0, "hasNext": False}

    r = await client.get("/api/v1/site/agent-runs", params={"limit": 1}, headers=headers(site))
    assert len(r.json()["data"]) == 1
    assert r.json()["pagination"]["hasNext"] is True

    r = await client.get(
        "/api/v1/site/agent-runs", params={"status": "done"}, headers=headers(site)
    )
    assert r.json()["data"] == []
    r = await client.get(
        "/api/v1/site/agent-runs", params={"status": "bogus"}, headers=headers(site)
    )
    assert r.status_code == 400


async def test_a_new_site_runs_every_desk_by_default(client, email):
    site = await new_site(client, email)

    async with unit_of_work() as db:
        await agent_schedule_service.plan_queue(db)
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site["id"], None, 100, 0)
    assert {r.agent_key for r in runs} == {d.key for d in SEED}


async def test_scheduler_queues_only_enabled_desks(client, email):
    site = await new_site(client, email)
    r = await client.put("/api/v1/site/desks", json={"desks": ["analytics"]}, headers=headers(site))
    assert r.status_code == 200

    async with unit_of_work() as db:
        await agent_schedule_service.plan_queue(db)
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site["id"], None, 100, 0)
    expected = {d.key for d in SEED if d.desk == "analytics"}
    assert {r.agent_key for r in runs} == expected
    assert all(r.status == "queued" for r in runs)

    async with unit_of_work() as db:
        await agent_schedule_service.plan_queue(db)
        again, total = await site_agent_runs.page(db, site["id"], None, 100, 0)
    assert total == len(expected)

    async with unit_of_work() as db:
        for run in again:
            await site_agent_runs.update(
                db,
                run.id,
                RunChanges(status="done", finished_at=datetime.now(UTC) - timedelta(days=40)),
            )
        await agent_schedule_service.plan_queue(db)
        later, total = await site_agent_runs.page(db, site["id"], ["queued"], 100, 0)
    assert {r.agent_key for r in later} == expected


async def test_execute_skips_and_runs_the_audit(client, email):
    site = await new_site(client, email)

    waiting = await run_now(client, site, "striking-distance")
    assert waiting.status == "waiting"
    assert waiting.skip_reason == "needs_search_console"

    no_data = await run_now(client, site, "what-changed")
    assert no_data.status == "waiting"
    assert no_data.skip_reason == "no_daily_data"

    nothing = await run_now(client, site, "site-audit")
    assert nothing.status == "skipped"
    assert nothing.skip_reason == "nothing_new"

    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        for path in ("/", "/pricing"):
            await db.execute(
                text(
                    "insert into site_pages (id, user_id, site_id, url, status, title) "
                    "values (:id, :u, :s, :url, 200, null)"
                ),
                {
                    "id": f"pg_{uuid.uuid4().hex[:10]}",
                    "u": user_id,
                    "s": site["id"],
                    "url": f"https://{site['domain']}{path}",
                },
            )
        await db.execute(
            text("update site set last_crawled_at = now() where id = :s"), {"s": site["id"]}
        )

    audited = await run_now(client, site, "site-audit")
    assert audited.status == "done", audited
    assert audited.summary.startswith("Checked 2 pages · ")

    again = await run_now(client, site, "site-audit")
    assert again.status == "skipped"
    assert again.skip_reason == "nothing_new"

    r = await client.get(
        "/api/v1/site/agent-runs", params={"status": "done"}, headers=headers(site)
    )
    assert [x["summary"] for x in r.json()["data"]] == [audited.summary]

    r = await client.get("/api/v1/site/desks", headers=headers(site))
    tech = next(d for d in r.json()["data"] if d["desk"] == "technical-seo")
    last = tech["agents"][0]["lastRun"]
    assert last["status"] == "skipped"
    assert last["skipReason"] == "nothing_new"


async def test_every_check_runs_against_real_tables(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    today = datetime.now(UTC).date()
    async with unit_of_work() as db:
        for i in range(40):
            day = today - timedelta(days=i)
            for page, position in (("/pricing", 11.0), ("/blog/pricing", 12.0)):
                await db.execute(
                    text(
                        "insert into site_search_daily (id, user_id, site_id, day, query, page,"
                        " device, country, clicks, impressions, position) values"
                        " (:id, :u, :s, :d, 'pricing tool', :p, 'DESKTOP', 'usa', 1, 20, :pos)"
                    ),
                    {
                        "id": f"ssd_{uuid.uuid4().hex[:10]}",
                        "u": user_id,
                        "s": site["id"],
                        "d": day,
                        "p": f"https://{site['domain']}{page}",
                        "pos": position,
                    },
                )
            await db.execute(
                text(
                    "insert into site_traffic_totals_daily (id, user_id, site_id, day, sessions,"
                    " key_events) values (:id, :u, :s, :d, :n, 2)"
                ),
                {
                    "id": f"std_{uuid.uuid4().hex[:10]}",
                    "u": user_id,
                    "s": site["id"],
                    "d": day,
                    "n": 200 if i < 7 else 100,
                },
            )

    results = {}
    for since in (None, datetime.now(UTC) - timedelta(days=1)):
        for name, check in CHECKS.items():
            if name == "site_audit":
                continue
            async with unit_of_work() as db:
                results[(name, since is None)] = await check(
                    db,
                    CheckContext(
                        user_id=user_id, site_id=site["id"], domain=site["domain"], since=since
                    ),
                )

    striking = results[("striking_distance", True)]
    assert striking.work
    assert '"pricing tool"' in striking.context
    split = results[("split_searches", True)]
    assert split.work
    assert "pricing tool" in split.context
    changed = results[("what_changed", True)]
    assert changed.work
    assert "visits: 200 a day" in changed.context
    assert results[("patterns", True)].reason == "not_enough_history"
    assert not results[("review_replies", True)].work
    assert results[("competitor_gaps", True)].reason == "needs_competitors"


async def test_a_run_goes_back_to_the_queue_when_the_api_is_down(client, email, monkeypatch):
    from src.agent_runner.api_client import ApiError

    site = await new_site(client, email)

    async def api_down(db, run):
        raise ApiError(502, "The Meelu api is unreachable")

    monkeypatch.setattr(background.agent_schedule_service, "prepare", api_down)
    changes = await run_now(client, site, "striking-distance")
    assert changes.status == "queued"
    async with unit_of_work() as db:
        runs, _ = await site_agent_runs.page(db, site["id"], ["queued"], 10, 0)
    assert [r.agent_key for r in runs] == ["striking-distance"]


async def test_agent_runs_filter_by_desk_agent_and_date_and_summarize(client, email):
    site = await new_site(client, email)
    domain = f"other-{uuid.uuid4().hex[:8]}.com"
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": "Other"}
    )
    assert r.status_code == 201, r.text
    other = r.json()["data"]

    ids = {}
    for key in ("striking-distance", "site-audit", "what-changed"):
        r = await client.post(
            "/api/v1/site/agent-runs", json={"agentKey": key}, headers=headers(site)
        )
        assert r.status_code == 201, r.text
        ids[key] = r.json()["data"]["id"]
    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": "site-audit"}, headers=headers(other)
    )
    assert r.status_code == 201, r.text

    old = datetime.now(UTC) - timedelta(days=10)
    async with unit_of_work() as db:
        await site_agent_runs.update(
            db, ids["striking-distance"], RunChanges(status="done", summary="Found two.")
        )
        await site_agent_runs.update(
            db, ids["what-changed"], RunChanges(status="failed", error="Boom.")
        )
        await db.execute(
            text("update site_agent_runs set created_at = :at where id = :id"),
            {"at": old, "id": ids["what-changed"]},
        )

    async def keys(**params):
        r = await client.get("/api/v1/site/agent-runs", params=params, headers=headers(site))
        assert r.status_code == 200, r.text
        return [x["agentKey"] for x in r.json()["data"]]

    assert await keys() == ["what-changed", "site-audit", "striking-distance"]
    assert await keys(desk="seo") == ["striking-distance"]
    assert await keys(desk=["seo", "analytics"]) == ["what-changed", "striking-distance"]
    assert await keys(agent="site-audit") == ["site-audit"]
    week_ago = (datetime.now(UTC) - timedelta(days=7)).isoformat()
    assert await keys(createdAfter=week_ago) == ["site-audit", "striking-distance"]
    assert await keys(createdBefore=week_ago) == ["what-changed"]
    assert await keys(status=["done", "failed"], createdAfter=week_ago) == ["striking-distance"]

    r = await client.get("/api/v1/site/agent-runs", params={"desk": "nope"}, headers=headers(site))
    assert r.status_code == 400

    r = await client.get("/api/v1/site/agent-runs/summary", headers=headers(site))
    assert r.status_code == 200, r.text
    assert r.json()["data"] == {
        "total": 3,
        "done": 1,
        "waiting": 0,
        "skipped": 0,
        "failed": 1,
        "stopped": 0,
        "active": 1,
    }

    r = await client.get(
        "/api/v1/site/agent-runs/summary",
        params={"createdAfter": week_ago, "desk": "seo"},
        headers=headers(site),
    )
    assert r.json()["data"] == {
        "total": 1,
        "done": 1,
        "waiting": 0,
        "skipped": 0,
        "failed": 0,
        "stopped": 0,
        "active": 0,
    }

    r = await client.get("/api/v1/site/agent-runs/summary", headers=headers(other))
    assert r.json()["data"] == {
        "total": 1,
        "done": 0,
        "waiting": 0,
        "skipped": 0,
        "failed": 0,
        "stopped": 0,
        "active": 1,
    }
