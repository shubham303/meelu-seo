from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.agent_runner.site_summary import sweep
from src.core.logging import get_logger
from src.settings import settings

log = get_logger()

SUMMARY_SWEEP_ID = "site_summary_sweep"


async def describe_sites() -> None:
    try:
        await sweep()
    except Exception as exc:
        log.error("agent_runner.cron.summary_sweep_failed", error=str(exc))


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
