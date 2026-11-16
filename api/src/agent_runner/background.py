import asyncio
import contextlib
import re
from collections.abc import Awaitable
from typing import Any, TypeVar

from src.agent_runner.api_client import ApiError
from src.agent_runner.hub import hub
from src.agent_runner.run_log import RunLog
from src.agent_runner.schemas import TurnRequest
from src.agent_runner.session import LiveSession, Turn, TurnError, new_turn_id
from src.agent_schedule.constants import STOPPED
from src.agent_schedule.schemas import RunChanges, RunOwned
from src.agent_schedule.service import RunPlan, agent_schedule_service, ended
from src.core.database import unit_of_work
from src.core.locks import skip_if_locked
from src.core.logging import get_logger
from src.settings import settings

log = get_logger()

T = TypeVar("T")

SCHEDULE_LOCK = "agent_schedule"
API_DOWN = 502
HEARTBEAT_SECONDS = 60.0
STOP_CHECK_SECONDS = 3.0
API_DOWN_PAUSE_SECONDS = 60.0
RUN_SECONDS = 20 * 60
SUMMARY_PREFIX = "Summary:"
SUMMARY_CHARS = 300
NO_SUMMARY = "Finished without a summary."

PREAMBLE = """This is a background run on a schedule. Nobody is reading along, and nobody can answer a question or approve a change, so do not ask anything. Use only the saves this job names; every other change is refused. When nothing is worth saving, save nothing."""

CLOSING = f"""When you are done, end your final message with one line that starts with "{SUMMARY_PREFIX}" and says in one plain sentence, for the website owner, what you found and what you saved."""


def run_message(prompt: str, context: str) -> str:
    return "\n\n".join(
        [PREAMBLE, prompt.strip(), "## What the check found\n" + context.strip(), CLOSING]
    )


def summary_of(text: str) -> str | None:
    marked = [
        line.strip()[len(SUMMARY_PREFIX) :].strip()
        for line in text.splitlines()
        if line.strip().startswith(SUMMARY_PREFIX)
    ]
    if marked and marked[-1]:
        return marked[-1][:SUMMARY_CHARS]
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    return sentences[-1].strip()[:SUMMARY_CHARS] if sentences else None


async def _beat(run_id: str) -> None:
    while True:
        await asyncio.sleep(HEARTBEAT_SECONDS)
        try:
            async with unit_of_work() as db:
                await agent_schedule_service.heartbeat(db, run_id)
        except Exception as exc:
            log.warning("agent_schedule.heartbeat_failed", run_id=run_id, error=str(exc))


async def _stopped(run_id: str) -> None:
    while True:
        await asyncio.sleep(STOP_CHECK_SECONDS)
        try:
            async with unit_of_work() as db:
                if await agent_schedule_service.is_stopped(db, run_id):
                    return
        except Exception as exc:
            log.warning("agent_schedule.stop_check_failed", run_id=run_id, error=str(exc))


async def _until_stopped(run_id: str, work: Awaitable[T]) -> T | None:
    job = asyncio.ensure_future(work)
    watch = asyncio.create_task(_stopped(run_id))
    try:
        await asyncio.wait({job, watch}, return_when=asyncio.FIRST_COMPLETED)
        if job.done():
            return job.result()
        job.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await job
        return None
    finally:
        watch.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await watch


async def run_session(plan: RunPlan) -> RunChanges:
    definition = plan.definition
    assert definition is not None
    payload = TurnRequest(
        action=definition.action,
        site_id=plan.run.site_id,
        message=run_message(definition.prompt, plan.context),
    )
    session = LiveSession(
        plan.run.user_id,
        payload,
        auto_allow={*definition.writes, *plan.limited_writes},
        auto_limits=plan.limited_writes,
        agent_key=definition.key,
        extra_writes=list(plan.limited_writes),
        model=definition.model,
    )
    texts: list[str] = []
    run_log = RunLog(plan.run.id)
    if plan.context.strip():
        run_log.add("brief", {"text": plan.context.strip()})

    def emit(event: str, data: dict[str, Any]) -> None:
        if event == "text":
            texts.append(str(data.get("text") or ""))
        run_log.on_event(event, data)

    turn = Turn(turn_id=new_turn_id(), user_id=plan.run.user_id, emit=emit, detailed=True)
    run_log.start()
    try:
        done = await _until_stopped(
            plan.run.id, asyncio.wait_for(session.send(payload, turn), RUN_SECONDS)
        )
        if done is None:
            return RunChanges(status=STOPPED)
    except TimeoutError:
        return ended(
            "failed",
            error="The run took too long and was stopped.",
            tokens_in=turn.input_tokens,
            tokens_out=turn.output_tokens,
        )
    except TurnError as exc:
        return ended(
            "failed",
            error=str(exc) or "The run failed.",
            tokens_in=turn.input_tokens,
            tokens_out=turn.output_tokens,
        )
    finally:
        await session.destroy()
        await run_log.close()
    tokens = {"tokens_in": done["inputTokens"], "tokens_out": done["outputTokens"]}
    if not done["ok"]:
        return ended("failed", error=done["error"], **tokens)
    return ended("done", summary=summary_of("".join(texts)) or NO_SUMMARY, **tokens)


async def execute(run: RunOwned) -> RunChanges:
    beat = asyncio.create_task(_beat(run.id))
    try:
        async with unit_of_work() as db:
            plan = await agent_schedule_service.prepare(db, run)
        changes = plan.finished or await run_session(plan)
    except ApiError as exc:
        if exc.status >= API_DOWN:
            log.warning("agent_schedule.api_down", run_id=run.id, agent=run.agent_key)
            changes = RunChanges(status="queued")
        else:
            log.error(
                "agent_schedule.run_failed", run_id=run.id, agent=run.agent_key, error=str(exc)
            )
            changes = ended("failed", error=str(exc) or "The run failed.")
    except Exception as exc:
        log.error("agent_schedule.run_failed", run_id=run.id, agent=run.agent_key, error=str(exc))
        changes = ended("failed", error=str(exc) or "The run failed.")
    finally:
        beat.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await beat
    async with unit_of_work() as db:
        await agent_schedule_service.finish(db, run.id, changes)
    if changes.status == STOPPED:
        log.info("agent_schedule.run_stopped", run_id=run.id, agent=run.agent_key)
    hub.publish(
        run.user_id,
        "agent-run:done",
        {"siteId": run.site_id, "agentKey": run.agent_key, "status": changes.status},
    )
    return changes


class RunQueue:
    def __init__(self) -> None:
        self.working: set[asyncio.Task] = set()
        self.paused_until = 0.0

    def room(self) -> int:
        return max(1, settings.meelu_agent_schedule_concurrency) - len(self.working)

    async def drain(self) -> int:
        if not settings.meelu_agent_schedule_enabled:
            return 0
        started = 0
        while self.room() > 0 and asyncio.get_running_loop().time() >= self.paused_until:
            async with unit_of_work() as db:
                run = await agent_schedule_service.claim(db)
            if run is None:
                break
            task = asyncio.create_task(self.work(run))
            self.working.add(task)
            task.add_done_callback(self.working.discard)
            started += 1
        return started

    async def work(self, run: RunOwned) -> None:
        try:
            changes = await execute(run)
        except Exception as exc:
            log.error("agent_schedule.work_failed", run_id=run.id, error=str(exc))
            return
        if changes.status == "queued":
            self.paused_until = asyncio.get_running_loop().time() + API_DOWN_PAUSE_SECONDS

    async def idle(self) -> None:
        while self.working:
            await asyncio.gather(*self.working, return_exceptions=True)


run_queue = RunQueue()


async def tick() -> int:
    if not settings.meelu_agent_schedule_enabled:
        return 0
    async with skip_if_locked(SCHEDULE_LOCK) as held:
        if not held:
            return 0
        async with unit_of_work() as db:
            await agent_schedule_service.ensure_seeded(db)
            stalled = await agent_schedule_service.fail_stalled(db)
            await agent_schedule_service.prune_events(db)
            queued = await agent_schedule_service.plan_queue(db)
        if queued or stalled:
            log.info("agent_schedule.queued", queued=queued, stalled=stalled)
    return await run_queue.drain()
