import asyncio
from datetime import date, timedelta

from src.connected_apps.catalog import SEARCH_CONSOLE
from src.connected_apps.service import connected_app_service
from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.google_sync import search_console
from src.seo.site_search.schemas import (
    SearchInspectionsIngestRequest,
    SearchPropertyRequest,
    SearchRowsIngestRequest,
    SearchSyncClaimResult,
    SearchSyncRecord,
    SearchSyncUpdateRequest,
)
from src.seo.site_search.service import site_search_service

log = get_logger()

POST_BATCH_DAYS = 14
POST_BATCH_ROWS = 50_000
HEARTBEAT_EVERY_DAYS = 7
INSPECT_PER_RUN = 300


def next_day(day: str) -> str:
    return (date.fromisoformat(day) + timedelta(days=1)).isoformat()


class SearchRun:
    def __init__(self, sync: SearchSyncRecord, user_id: str) -> None:
        self.sync = sync
        self.user_id = user_id
        self.site_id = sync.site_id
        self.days_done = 0
        self.rows_stored = 0
        self.pages_inspected = 0
        self.notes: list[str] = []
        self.pending: list[dict] = []
        self.pending_rows = 0

    async def patch(self, **fields) -> None:
        async with unit_of_work() as db:
            await site_search_service.patch_sync(
                db, self.user_id, self.site_id, self.sync.id, SearchSyncUpdateRequest(**fields)
            )

    async def cancelled(self) -> bool:
        async with unit_of_work() as db:
            current = await site_search_service.get_sync(
                db, self.user_id, self.site_id, self.sync.id
            )
        return current.status == "cancelled"

    async def account(self) -> str:
        async with unit_of_work() as db:
            row = await connected_app_service.source_account(
                db, self.user_id, self.site_id, SEARCH_CONSOLE
            )
        return row.account_id

    async def flush(self) -> None:
        if not self.pending:
            return
        batch, self.pending, self.pending_rows = self.pending, [], 0
        async with unit_of_work() as db:
            res = await site_search_service.ingest_days(
                db,
                self.user_id,
                self.site_id,
                SearchRowsIngestRequest.model_validate({"days": batch}),
            )
        self.rows_stored += res.rows

    async def queue_day(self, entry: dict) -> None:
        self.pending.append(entry)
        self.pending_rows += len(entry["rows"]) + len(entry["pages"])
        if len(self.pending) >= POST_BATCH_DAYS or self.pending_rows >= POST_BATCH_ROWS:
            await self.flush()

    async def resolve_property(self, account_id: str, plan: SearchSyncClaimResult) -> str | None:
        if plan.property:
            return plan.property
        properties = await search_console.list_properties(account_id)
        matches = search_console.matching_properties(plan.domain, properties)
        if len(matches) == 1:
            prop = matches[0]["siteUrl"]
            async with unit_of_work() as db:
                await site_search_service.set_property(
                    db, self.user_id, self.site_id, SearchPropertyRequest(property=prop)
                )
            return prop
        if not matches:
            readable = ", ".join(p["siteUrl"] for p in properties) or "none"
            message = (
                f"No Search Console property matches {plan.domain}. This Google account can read: "
                f"{readable}. Pick the property on the Search performance screen."
            )
        else:
            listed = ", ".join(m["siteUrl"] for m in matches)
            message = (
                f"{plan.domain} matches more than one property ({listed}). They are different "
                f"properties and report different numbers — pick one on the Search performance screen."
            )
        await self.patch(status="failed", error=message)
        return None

    async def run(self, plan: SearchSyncClaimResult) -> None:
        try:
            account_id = await self.account()
            prop = await self.resolve_property(account_id, plan)
            if prop is None:
                return
            await self.patch(property=prop)

            day = plan.start_day
            while day <= plan.end_day:
                rows, totals, pages = await asyncio.gather(
                    search_console.analytics_day(account_id, prop, day),
                    search_console.totals_day(account_id, prop, day),
                    search_console.pages_day(account_id, prop, day),
                )
                await self.queue_day(
                    {"day": day, "final": True, "rows": rows, "totals": totals, "pages": pages}
                )
                self.days_done += 1
                if self.days_done % HEARTBEAT_EVERY_DAYS == 0:
                    await self.patch(days_done=self.days_done, rows_stored=self.rows_stored)
                    if await self.cancelled():
                        await self.flush()
                        return
                day = next_day(day)

            for fresh in plan.fresh_days or []:
                totals, pages = await asyncio.gather(
                    search_console.totals_day(account_id, prop, fresh, "all"),
                    search_console.pages_day(account_id, prop, fresh, "all"),
                )
                await self.queue_day(
                    {"day": fresh, "final": False, "rows": [], "totals": totals, "pages": pages}
                )
            await self.flush()

            await self.inspect(account_id, prop)
            if await self.cancelled():
                return
            await self.patch(
                status="completed",
                days_done=self.days_done,
                rows_stored=self.rows_stored,
                pages_inspected=self.pages_inspected,
                notes=self.notes,
            )
            log.info(
                "google_sync.search.completed",
                site_id=self.site_id,
                days=self.days_done,
                rows=self.rows_stored,
                inspected=self.pages_inspected,
            )
        except Exception as e:
            log.error("google_sync.search.failed", site_id=self.site_id, error=str(e))
            await self.patch(status="failed", error=str(e)[:500] or type(e).__name__)

    async def inspect(self, account_id: str, prop: str) -> None:
        async with unit_of_work() as db:
            targets = await site_search_service.inspection_targets(
                db, self.user_id, self.site_id, INSPECT_PER_RUN
            )
        inspections = []
        for url in targets.urls:
            try:
                inspections.append(await search_console.inspect(account_id, prop, url))
            except Exception as e:
                self.notes.append(f"Index inspection stopped early: {e}")
                break
            self.pages_inspected += 1
        if inspections:
            async with unit_of_work() as db:
                await site_search_service.ingest_inspections(
                    db,
                    self.user_id,
                    self.site_id,
                    SearchInspectionsIngestRequest.model_validate({"inspections": inspections}),
                )
