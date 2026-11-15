from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.agent_runner import background
from src.agent_runner.site_summary import sweep
from src.core.logging import get_logger
from src.settings import settings

log = get_logger()

SUMMARY_SWEEP_ID = "site_summary_sweep"
AGENT_SCHEDULE_ID = "agent_schedule"
AGENT_QUEUE_ID = "agent_queue"


async def describe_sites() -> None:
    try:
        await sweep()
    except Exception as exc:
        log.error("agent_runner.cron.summary_sweep_failed", error=str(exc))


async def run_agents() -> None:
    try:
        await background.tick()
    except Exception as exc:
        log.error("agent_runner.cron.agent_schedule_failed", error=str(exc))


async def claim_runs() -> None:
    try:
        await background.run_queue.drain()
    except Exception as exc:
        log.error("agent_runner.cron.agent_queue_failed", error=str(exc))


def register(scheduler: AsyncIOScheduler) -> None:
    scheduler.add_job(
        describe_sites,
        "interval",
        minutes=settings.agent_runner_summary_sweep_minutes,
        next_run_time=datetime.now(UTC)
        + timedelta(seconds=settings.agent_runner_summary_first_sweep_seconds),
        id=SUMMARY_SWEEP_ID,
        replace_existing=True,
        max_instances=1,
    )
    if settings.meelu_agent_schedule_enabled:
        scheduler.add_job(
            run_agents,
            "interval",
            minutes=settings.meelu_agent_schedule_minutes,
            next_run_time=datetime.now(UTC)
            + timedelta(seconds=settings.meelu_agent_schedule_first_seconds),
            id=AGENT_SCHEDULE_ID,
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        scheduler.add_job(
            claim_runs,
            "interval",
            seconds=settings.meelu_agent_queue_poll_seconds,
            id=AGENT_QUEUE_ID,
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
