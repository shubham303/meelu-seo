from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import HTTPException

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.credits.service import InsufficientCreditsError
from src.local_seo.service import local_seo_service
from src.settings import settings

log = get_logger()

SCHEDULE_ID = "local_seo_scheduled_scans"
SCHEDULE_MINUTES = 60


async def scheduled_scans() -> None:
    if not settings.local_seo_enabled:
        return
    try:
        async with unit_of_work() as db:
            due = await local_seo_service.due_scans(db)
    except Exception as exc:
        log.error("local_seo.cron.list_failed", error=str(exc))
        return
    for user_id, site_id, location_id, keyword_id in due:
        try:
            async with unit_of_work() as db:
                await local_seo_service.start_scan(
                    db, user_id, site_id, location_id, keyword_id, None, False, "schedule"
                )
        except (HTTPException, InsufficientCreditsError) as exc:
            log.info(
                "local_seo.cron.scan_skipped",
                location_id=location_id,
                keyword_id=keyword_id,
                reason=str(getattr(exc, "detail", exc)),
            )
        except Exception as exc:
            log.error("local_seo.cron.scan_failed", location_id=location_id, error=str(exc))


def register(scheduler: AsyncIOScheduler) -> None:
    scheduler.add_job(
        scheduled_scans,
        "interval",
        minutes=SCHEDULE_MINUTES,
        next_run_time=datetime.now(UTC),
        id=SCHEDULE_ID,
        replace_existing=True,
        max_instances=1,
    )
