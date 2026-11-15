import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import text

from src.agent_runner import background
from src.agent_runner.run_log import RunLog
from src.agent_schedule.repository import agent_definitions, site_agent_runs
from src.agent_schedule.schemas import RunChanges
from src.agent_schedule.service import RunPlan, agent_schedule_service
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


async def queued(client, site, key="striking-distance") -> str:
    r = await client.post("/api/v1/site/agent-runs", json={"agentKey": key}, headers=headers(site))
    assert r.status_code == 201, r.text
    return r.json()["data"]["id"]


async def start(run_id: str) -> None:
    async with unit_of_work() as db:
        await site_agent_runs.update(
            db, run_id, RunChanges(status="running", started_at=datetime.now(UTC))
        )


async def events(client, site, run_id, **params):
    r = await client.get(
        f"/api/v1/site/agent-runs/{run_id}/events", params=params, headers=headers(site)
    )
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def test_events_are_saved_and_read_back_in_order(client, email):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    await start(run_id)

    log = RunLog(run_id)
    log.add("brief", {"text": "Searches close to page one."})
    log.on_event("text", {"text": "Looking at "})
    log.on_event("text", {"text": "your searches."})
    log.on_event("tool_call", {"id": "t1", "name": "run_sql", "input": {"sql": "select 1"}})
    await log.flush()
    log.on_event("tool_result", {"id": "t1", "error": False, "content": "x" * 10_000})
    log.on_event("text", {"text": "Saved one."})
    await log.flush()
    await log.flush()

    page = await events(client, site, run_id)
    assert page["run"]["id"] == run_id
    assert page["run"]["status"] == "running"
    assert page["run"]["step"] == "run_sql"
    assert page["hasMore"] is False
    got = page["events"]
    assert [e["seq"] for e in got] == [1, 2, 3, 4, 5]
    assert [e["kind"] for e in got] == ["brief", "text", "tool", "result", "text"]
    assert got[1]["data"] == {"text": "Looking at your searches."}
    assert got[2]["data"]["name"] == "run_sql"
    assert len(got[3]["data"]["text"]) == 4000

    first = await events(client, site, run_id, after=0, limit=2)
    assert [e["seq"] for e in first["events"]] == [1, 2]
    assert first["hasMore"] is True
    rest = await events(client, site, run_id, after=2, limit=2)
    assert [e["seq"] for e in rest["events"]] == [3, 4]
    tail = await events(client, site, run_id, after=4)
    assert [e["seq"] for e in tail["events"]] == [5]
    assert (await events(client, site, run_id, after=5))["events"] == []

    again = RunLog(run_id)
    again.on_event("text", {"text": "Second attempt."})
    await again.flush()
    assert [e["seq"] for e in (await events(client, site, run_id, after=5))["events"]] == [6]

    r = await client.get(f"/api/v1/site/agent-runs/{run_id}", headers=headers(site))
    assert r.status_code == 200, r.text
    assert r.json()["data"]["step"] == "run_sql"

    r = await client.get(
        f"/api/v1/site/agent-runs/{run_id}/events", params={"limit": 0}, headers=headers(site)
    )
    assert r.status_code == 400


async def test_active_runs_filter_takes_several_statuses(client, email):
    site = await new_site(client, email)
    running = await queued(client, site)
    await start(running)
    waiting = await queued(client, site, "site-audit")

    r = await client.get(
        "/api/v1/site/agent-runs",
        params=[("status", "queued"), ("status", "running")],
        headers=headers(site),
    )
    assert r.status_code == 200, r.text
    assert {x["id"] for x in r.json()["data"]} == {running, waiting}
    r = await client.get(
        "/api/v1/site/agent-runs", params={"status": "running"}, headers=headers(site)
    )
    assert [x["id"] for x in r.json()["data"]] == [running]


async def test_a_run_is_only_visible_on_its_own_site(client, email):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    other_site = await new_site(client, email)

    r = await client.get(f"/api/v1/site/agent-runs/{run_id}", headers=headers(other_site))
    assert r.status_code == 404
    r = await client.get(f"/api/v1/site/agent-runs/{run_id}/events", headers=headers(other_site))
    assert r.status_code == 404

    stranger = await new_site(client, f"other-{email}")
    r = await client.get(f"/api/v1/site/agent-runs/{run_id}/events", headers=headers(stranger))
    assert r.status_code == 404
    r = await client.get(f"/api/v1/site/agent-runs/{run_id}/events", headers=headers(site))
    assert r.status_code == 404


async def test_old_events_are_pruned(client, email):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    log = RunLog(run_id)
    for i in range(3):
        log.on_event("tool_call", {"id": f"t{i}", "name": "run_sql", "input": {}})
    await log.flush()
    async with unit_of_work() as db:
        await db.execute(
            text(
                "update site_agent_run_events set created_at = now() - interval '31 days' "
                "where run_id = :r and seq <= 2"
            ),
            {"r": run_id},
        )
    async with unit_of_work() as db:
        assert await agent_schedule_service.prune_events(db) >= 2
    page = await events(client, site, run_id)
    assert [e["seq"] for e in page["events"]] == [3]

    async with unit_of_work() as db:
        await agent_schedule_service.prune_events(db, now=datetime.now(UTC) + timedelta(days=31))
    assert (await events(client, site, run_id))["events"] == []


class FakeSession:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.destroyed = False

    async def send(self, payload, turn) -> dict[str, Any]:
        assert turn.detailed is True
        turn.emit("text", {"text": "Checking the searches."})
        turn.emit("tool_call", {"id": "t1", "name": "save_seo_suggestion", "input": {"k": "v"}})
        turn.emit("tool_result", {"id": "t1", "error": False, "content": "Saved."})
        turn.emit("wrote", {"tool": "save_seo_suggestion"})
        turn.emit("text", {"text": "\n\nSummary: Saved one suggestion."})
        return {"ok": True, "inputTokens": 5, "outputTokens": 6, "error": None}

    async def destroy(self) -> None:
        self.destroyed = True


async def test_a_background_run_records_its_conversation(client, email, monkeypatch):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    await start(run_id)
    monkeypatch.setattr(background, "LiveSession", FakeSession)
    async with unit_of_work() as db:
        run = await site_agent_runs.get(db, run_id)
        definition = await agent_definitions.get(db, "striking-distance")
    changes = await background.run_session(
        RunPlan(run=run, definition=definition, context="Searches close to page one.")
    )
    assert changes.status == "done"
    assert changes.summary == "Saved one suggestion."

    got = (await events(client, site, run_id))["events"]
    assert [e["kind"] for e in got] == ["brief", "text", "tool", "result", "wrote", "text"]
    assert got[0]["data"] == {"text": "Searches close to page one."}
    assert got[2]["data"]["name"] == "save_seo_suggestion"
    assert got[4]["data"] == {"tool": "save_seo_suggestion"}
    assert got[5]["data"]["text"].endswith("Summary: Saved one suggestion.")
