import asyncio
import contextlib
from types import SimpleNamespace

from src.agent_runner import background
from src.agent_schedule.schemas import RunChanges
from src.settings import settings


@contextlib.asynccontextmanager
async def no_db():
    yield None


def fake_queue(monkeypatch, runs: list, outcome: str = "done"):
    release = asyncio.Event()
    started: list[str] = []

    async def claim(db):
        return runs.pop(0) if runs else None

    async def execute(run):
        started.append(run.id)
        await release.wait()
        return RunChanges(status=outcome)

    monkeypatch.setattr(background, "unit_of_work", no_db)
    monkeypatch.setattr(background.agent_schedule_service, "claim", claim)
    monkeypatch.setattr(background, "execute", execute)
    monkeypatch.setattr(settings, "meelu_agent_schedule_concurrency", 2)
    monkeypatch.setattr(settings, "meelu_agent_schedule_enabled", True)
    return release, started


async def test_drain_claims_up_to_the_free_slots_and_refills_them(monkeypatch):
    runs = [SimpleNamespace(id=f"arun_{i}") for i in range(3)]
    release, started = fake_queue(monkeypatch, runs)
    queue = background.RunQueue()

    assert await queue.drain() == 2
    await asyncio.sleep(0)
    assert started == ["arun_0", "arun_1"]
    assert await queue.drain() == 0

    release.set()
    await queue.idle()
    assert await queue.drain() == 1
    await queue.idle()
    assert started == ["arun_0", "arun_1", "arun_2"]


async def test_a_run_sent_back_to_the_queue_pauses_claiming(monkeypatch):
    runs = [SimpleNamespace(id="arun_0"), SimpleNamespace(id="arun_1")]
    release, _ = fake_queue(monkeypatch, runs, outcome="queued")
    release.set()
    queue = background.RunQueue()

    assert await queue.drain() == 2
    await queue.idle()
    assert queue.paused_until > asyncio.get_running_loop().time()
    runs.append(SimpleNamespace(id="arun_2"))
    assert await queue.drain() == 0
