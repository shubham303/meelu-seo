from sqlalchemy import text

from src.agent_schedule.definitions import SEED
from src.agent_schedule.repository import site_agent_runs
from src.agent_schedule.service import agent_schedule_service
from src.core.database import unit_of_work
from src.settings import settings
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of


async def queue(site_id: str, keys: list[str]) -> list[str]:
    user_id = await owner_of(site_id)
    ids = []
    async with unit_of_work() as db:
        for key in keys:
            run = await site_agent_runs.create(db, user_id, site_id, key, 1)
            ids.append(run.id)
    return ids


async def claim():
    async with unit_of_work() as db:
        return await agent_schedule_service.claim(db)


async def test_a_busy_site_does_not_block_another_site(client, email, monkeypatch):
    monkeypatch.setattr(settings, "meelu_agent_schedule_per_site", 2)
    async with unit_of_work() as db:
        await db.execute(
            text(
                "update site_agent_runs set status = 'skipped', finished_at = now()"
                " where status in ('queued', 'running')"
            )
        )
    busy = await new_site(client, email)
    quiet = await new_site(client, f"other-{email}")
    busy_runs = await queue(busy["id"], [d.key for d in SEED[:6]])
    quiet_runs = await queue(quiet["id"], [SEED[0].key])

    first, second, third = await claim(), await claim(), await claim()
    assert [first.id, second.id] == [busy_runs[0], quiet_runs[0]]
    assert third.id == busy_runs[1]
    assert third.status == "running"
    assert await claim() is None

    async with unit_of_work() as db:
        await db.execute(
            text("update site_agent_runs set status = 'done' where id = :id"), {"id": first.id}
        )
    assert (await claim()).id == busy_runs[2]
    assert await claim() is None
