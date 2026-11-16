import asyncio
from datetime import UTC, datetime

from src.agent_runner import background
from src.agent_schedule.repository import site_agent_runs
from src.agent_schedule.schemas import RunChanges, RunEventDraft
from src.agent_schedule.service import agent_schedule_service
from src.core.database import unit_of_work
from tests.integration.agent_schedule.test_agent_schedule import headers, new_site


async def queued(client, site, key="site-audit"):
    r = await client.post("/api/v1/site/agent-runs", json={"agentKey": key}, headers=headers(site))
    assert r.status_code == 201, r.text
    return r.json()["data"]["id"]


async def test_stopping_a_queued_run_marks_it_stopped(client, email):
    site = await new_site(client, email)
    run_id = await queued(client, site)

    r = await client.post(f"/api/v1/site/agent-runs/{run_id}/stop", headers=headers(site))
    assert r.status_code == 200, r.text
    body = r.json()["data"]
    assert body["status"] == "stopped"
    assert body["error"] == "You stopped this run."
    assert body["finishedAt"]

    r = await client.post(f"/api/v1/site/agent-runs/{run_id}/stop", headers=headers(site))
    assert r.status_code == 409

    r = await client.get("/api/v1/site/agent-runs/summary", headers=headers(site))
    assert r.json()["data"]["stopped"] == 1

    r = await client.post("/api/v1/site/agent-runs/run_missing/stop", headers=headers(site))
    assert r.status_code == 404


async def test_a_finished_run_keeps_stopped_when_the_runner_reports_late(client, email):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    async with unit_of_work() as db:
        await site_agent_runs.update(
            db, run_id, RunChanges(status="running", started_at=datetime.now(UTC))
        )
    r = await client.post(f"/api/v1/site/agent-runs/{run_id}/stop", headers=headers(site))
    assert r.json()["data"]["status"] == "stopped"

    async with unit_of_work() as db:
        await agent_schedule_service.finish(db, run_id, RunChanges(status="done", summary="late"))
    async with unit_of_work() as db:
        run = await site_agent_runs.get(db, run_id)
    assert run.status == "stopped"


async def test_the_runner_cancels_a_stopped_run(client, email, monkeypatch):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    monkeypatch.setattr(background, "STOP_CHECK_SECONDS", 0.05)
    cancelled = asyncio.Event()

    async def forever():
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    async def stop_soon():
        await asyncio.sleep(0.1)
        async with unit_of_work() as db:
            await agent_schedule_service.stop_run(db, site["id"], run_id)

    result, _ = await asyncio.gather(background._until_stopped(run_id, forever()), stop_soon())
    assert result is None
    assert cancelled.is_set()

    async def quick():
        return "ok"

    assert await background._until_stopped(run_id, quick()) == "ok"


async def test_runs_cut_off_by_a_restart_go_back_to_the_queue(client, email):
    site = await new_site(client, email)
    run_id = await queued(client, site)
    async with unit_of_work() as db:
        await site_agent_runs.update(
            db,
            run_id,
            RunChanges(status="running", started_at=datetime.now(UTC), step="reading pages"),
        )
        await agent_schedule_service.record_events(
            db, run_id, 1, [RunEventDraft(kind="text", data={"text": "half done"})]
        )

    async with unit_of_work() as db:
        assert await agent_schedule_service.requeue_interrupted(db) >= 1

    async with unit_of_work() as db:
        run = await site_agent_runs.get(db, run_id)
        events = await agent_schedule_service.last_event_seq(db, run_id)
    assert run.status == "queued"
    assert run.started_at is None
    assert events == 0
