from datetime import date, timedelta

from src.connected_apps.catalog import ANALYTICS
from src.connected_apps.service import connected_app_service
from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.google_sync import analytics
from src.seo.site_traffic.schemas import (
    TrafficRowsIngestRequest,
    TrafficSyncClaimResult,
    TrafficSyncRecord,
    TrafficSyncUpdateRequest,
)
from src.seo.site_traffic.service import site_traffic_service

log = get_logger()

CHUNK_DAYS = 28
POST_BATCH_ROWS = 5000
NO_PROPERTY = (
    "No Google Analytics property is chosen for this website yet. Pick the property that reports "
    "on it on the Traffic screen — Analytics does not say which website a property measures, so "
    "it cannot be matched automatically."
)


def add_days(day: str, count: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=count)).isoformat()


def span_days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days + 1


class TrafficRun:
    def __init__(self, sync: TrafficSyncRecord, user_id: str) -> None:
        self.sync = sync
        self.user_id = user_id
        self.site_id = sync.site_id
        self.days_done = 0
        self.rows_stored = 0

    async def patch(self, **fields) -> None:
        async with unit_of_work() as db:
            await site_traffic_service.patch_sync(
                db, self.user_id, self.site_id, self.sync.id, TrafficSyncUpdateRequest(**fields)
            )

    async def post(self, report: str, rows: list[dict]) -> None:
        for i in range(0, len(rows), POST_BATCH_ROWS):
            async with unit_of_work() as db:
                res = await site_traffic_service.ingest_rows(
                    db,
                    self.user_id,
                    self.site_id,
                    TrafficRowsIngestRequest(report=report, rows=rows[i : i + POST_BATCH_ROWS]),
                )
            self.rows_stored += res.stored

    async def cancelled(self) -> bool:
        async with unit_of_work() as db:
            current = await site_traffic_service.get_sync(db, self.site_id, self.sync.id)
        return current.status == "cancelled"

    async def run(self, plan: TrafficSyncClaimResult) -> None:
        try:
            if not plan.property:
                await self.patch(status="failed", error=NO_PROPERTY)
                return
            async with unit_of_work() as db:
                account_id = (
                    await connected_app_service.source_account(
                        db, self.user_id, self.site_id, ANALYTICS
                    )
                ).account_id
            await self.patch(property=plan.property)

            start = plan.start_day
            while start <= plan.end_day:
                end = min(add_days(start, CHUNK_DAYS - 1), plan.end_day)
                for report, dimensions, metrics, columns in analytics.REPORTS:
                    raw = await analytics.run_report(
                        account_id, plan.property, start, end, dimensions, metrics
                    )
                    await self.post(report, [analytics.shaped(r, columns) for r in raw])
                self.days_done += span_days(start, end)
                await self.patch(days_done=self.days_done, rows_stored=self.rows_stored)
                if await self.cancelled():
                    return
                start = add_days(end, 1)

            await self.patch(
                status="completed", days_done=self.days_done, rows_stored=self.rows_stored
            )
            log.info(
                "google_sync.traffic.completed",
                site_id=self.site_id,
                days=self.days_done,
                rows=self.rows_stored,
            )
        except Exception as e:
            log.error("google_sync.traffic.failed", site_id=self.site_id, error=str(e))
            await self.patch(status="failed", error=str(e)[:500] or type(e).__name__)
