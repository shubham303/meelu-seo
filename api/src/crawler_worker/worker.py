import asyncio
import signal
import sys

import sentry_sdk

import src.core.tables  # noqa: F401
from src.core.database import engine, unit_of_work
from src.core.locks import skip_if_locked
from src.core.logging import configure_error_reporting, configure_logging, get_logger
from src.crawl_jobs.service import crawl_job_service
from src.crawler_worker.job import run_job
from src.crawler_worker.settings import CrawlerSettings, crawler_settings

log = get_logger()

stopping = asyncio.Event()


async def sleep_or_stop(seconds: float) -> None:
    try:
        await asyncio.wait_for(stopping.wait(), timeout=seconds)
    except TimeoutError:
        pass


async def schedule_once(settings: CrawlerSettings) -> int:
    async with skip_if_locked("crawler:schedule") as held:
        if not held:
            return 0
        async with unit_of_work() as db:
            opened = await crawl_job_service.schedule_due(db, settings.meelu_crawl_every_hours)
    if opened:
        log.info("crawler.schedule.opened", jobs=len(opened))
    return len(opened)


async def schedule_loop(settings: CrawlerSettings) -> None:
    while not stopping.is_set():
        try:
            await schedule_once(settings)
        except Exception as e:
            log.error("crawler.schedule.failed", error=str(e))
            sentry_sdk.capture_exception(e)
        await sleep_or_stop(settings.meelu_crawl_schedule_tick_seconds)


async def claim() -> object | None:
    async with unit_of_work() as db:
        return await crawl_job_service.claim_next(db)


async def job_loop(slot: int, settings: CrawlerSettings) -> None:
    while not stopping.is_set():
        try:
            plan = await claim()
        except Exception as e:
            log.error("crawler.claim.failed", slot=slot, error=str(e))
            sentry_sdk.capture_exception(e)
            plan = None
        if plan is None:
            await sleep_or_stop(settings.meelu_crawl_poll_seconds)
            continue
        try:
            await run_job(plan)
        except Exception as e:
            log.error("crawler.job.crashed", slot=slot, error=str(e))
            sentry_sdk.capture_exception(e)


async def run(settings: CrawlerSettings) -> None:
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stopping.set)
    log.info(
        "crawler.ready",
        parallel_sites=settings.meelu_crawl_parallel_sites,
        every_hours=settings.meelu_crawl_every_hours,
        skip_recent_hours=settings.meelu_crawl_skip_recent_hours,
        browser=settings.meelu_crawl_browser == "1",
    )
    try:
        await asyncio.gather(
            schedule_loop(settings),
            *(job_loop(i, settings) for i in range(max(1, settings.meelu_crawl_parallel_sites))),
        )
    finally:
        await engine.dispose()


def main() -> None:
    configure_logging()
    configure_error_reporting()
    settings = crawler_settings()
    if not settings.database_url:
        log.error("crawler.startup.database_url_missing")
        sys.exit(1)
    if settings.meelu_crawl_disabled == "1":
        log.info("crawler.startup.disabled")
        sys.exit(0)
    asyncio.run(run(settings))
