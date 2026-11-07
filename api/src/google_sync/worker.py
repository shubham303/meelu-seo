import asyncio
import signal
import sys
from datetime import UTC, datetime, timedelta

import sentry_sdk

import src.core.tables  # noqa: F401
from src.connected_apps.catalog import ANALYTICS, SEARCH_CONSOLE
from src.connected_apps.service import connected_app_service
from src.core.database import engine, unit_of_work
from src.core.locks import skip_if_locked
from src.core.logging import configure_error_reporting, configure_logging, get_logger
from src.google_sync.first_sync import start_all_first_syncs
from src.google_sync.search_run import SearchRun
from src.google_sync.settings import GoogleSyncSettings, google_sync_settings
from src.google_sync.traffic_run import TrafficRun
from src.seo.site_search.repositories.site_search_sync import site_search_syncs
from src.seo.site_search.schemas import SearchSyncClaimResult
from src.seo.site_search.service import site_search_service
from src.seo.site_traffic.repositories.site_traffic_sync import site_traffic_syncs
from src.seo.site_traffic.schemas import TrafficSyncClaimResult
from src.seo.site_traffic.service import site_traffic_service
from src.sites.repository import sites

log = get_logger()

stopping = asyncio.Event()


async def sleep_or_stop(seconds: float) -> None:
    try:
        await asyncio.wait_for(stopping.wait(), timeout=seconds)
    except TimeoutError:
        pass


def due(latest, cutoff: datetime) -> bool:
    return latest is None or latest.created_at < cutoff


async def schedule_once(settings: GoogleSyncSettings) -> int:
    async with skip_if_locked("google_sync:schedule") as held:
        if not held:
            return 0
        cutoff = datetime.now(UTC) - timedelta(hours=settings.meelu_google_sync_every_hours)
        opened = 0
        async with unit_of_work() as db:
            for row in await connected_app_service.sources_connected(db, SEARCH_CONSOLE):
                site = await sites.get(db, row.user_id, row.site_id)
                if site is None or site.status != "active":
                    continue
                if due(await site_search_syncs.latest(db, row.site_id), cutoff):
                    started = await site_search_service.start_sync(
                        db, row.user_id, row.site_id, "schedule"
                    )
                    opened += int(started.started)
            for row in await connected_app_service.sources_connected(db, ANALYTICS):
                site = await sites.get(db, row.user_id, row.site_id)
                if site is None or site.status != "active" or not site.ga_property:
                    continue
                recent = await site_traffic_syncs.list_recent(db, row.site_id, limit=1)
                if due(recent[0] if recent else None, cutoff):
                    started = await site_traffic_service.start_sync(
                        db, row.user_id, row.site_id, "schedule"
                    )
                    opened += int(started.started)
    if opened:
        log.info("google_sync.schedule.opened", syncs=opened)
    return opened


async def schedule_loop(settings: GoogleSyncSettings) -> None:
    while not stopping.is_set():
        try:
            await schedule_once(settings)
        except Exception as e:
            log.error("google_sync.schedule.failed", error=str(e))
            sentry_sdk.capture_exception(e)
        await sleep_or_stop(settings.meelu_google_sync_tick_seconds)


async def first_sync_loop(settings: GoogleSyncSettings) -> None:
    while not stopping.is_set():
        try:
            async with skip_if_locked("google_sync:first") as held:
                if held:
                    async with unit_of_work() as db:
                        started = await start_all_first_syncs(db)
                    if started:
                        log.info("google_sync.first.started", syncs=started)
        except Exception as e:
            log.error("google_sync.first.failed", error=str(e))
            sentry_sdk.capture_exception(e)
        await sleep_or_stop(settings.meelu_google_sync_first_poll_seconds)


async def claim_search() -> tuple[SearchRun, SearchSyncClaimResult] | None:
    async with unit_of_work() as db:
        queued = await site_search_syncs.next_queued(db)
        if queued is None:
            return None
        sync, user_id = queued
        plan = await site_search_service.claim_sync(db, user_id, sync.site_id, sync.id)
    return SearchRun(sync, user_id), plan


async def claim_traffic() -> tuple[TrafficRun, TrafficSyncClaimResult] | None:
    async with unit_of_work() as db:
        queued = await site_traffic_syncs.next_queued(db)
        if queued is None:
            return None
        sync, user_id = queued
        plan = await site_traffic_service.claim_sync(db, user_id, sync.site_id, sync.id)
    return TrafficRun(sync, user_id), plan


async def run_next(claim) -> bool:
    claimed = await claim()
    if claimed is None:
        return False
    run, plan = claimed
    await run.run(plan)
    return True


async def job_loop(name: str, claim, settings: GoogleSyncSettings) -> None:
    while not stopping.is_set():
        try:
            worked = await run_next(claim)
        except Exception as e:
            log.error("google_sync.job.crashed", loop=name, error=str(e))
            sentry_sdk.capture_exception(e)
            worked = False
        if not worked:
            await sleep_or_stop(settings.meelu_google_sync_poll_seconds)


async def run(settings: GoogleSyncSettings) -> None:
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stopping.set)
    log.info("google_sync.ready", every_hours=settings.meelu_google_sync_every_hours)
    try:
        await asyncio.gather(
            schedule_loop(settings),
            first_sync_loop(settings),
            job_loop("search", claim_search, settings),
            job_loop("traffic", claim_traffic, settings),
        )
    finally:
        await engine.dispose()


def main() -> None:
    configure_logging()
    configure_error_reporting()
    settings = google_sync_settings()
    if not settings.database_url:
        log.error("google_sync.startup.database_url_missing")
        sys.exit(1)
    if settings.meelu_google_sync_disabled == "1":
        log.info("google_sync.startup.disabled")
        sys.exit(0)
    asyncio.run(run(settings))
