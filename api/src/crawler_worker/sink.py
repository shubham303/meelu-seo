import time

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.crawl_jobs.schemas import CrawlJobUpdateRequest
from src.crawl_jobs.service import crawl_job_service
from src.page_renders.schemas import PageRenderCreateRequest
from src.page_renders.service import page_render_service
from src.site_pages.repositories.pages import site_pages
from src.site_pages.schemas import SitePageBatchRequest
from src.site_pages.schemas.links import SitePageOutlinksRequest, internal_link_urls
from src.site_pages.service import site_page_service
from src.site_pages.url import normalise_url

log = get_logger()

OUTLINK_BATCH = 100


class CrawlSink:
    def __init__(
        self, user_id: str, site_id: str, job_id: str, batch_size: int, heartbeat_seconds: float
    ) -> None:
        self.user_id = user_id
        self.site_id = site_id
        self.job_id = job_id
        self.batch_size = max(1, batch_size)
        self.heartbeat_seconds = heartbeat_seconds
        self.pending: list[dict] = []
        self.linked: list[dict] = []
        self.read_offset = 0
        self.stored = 0
        self.versions = 0
        self.save_failed = False
        self.stop_requested = False
        self._last_beat = 0.0

    def add(self, row: dict) -> None:
        self.pending.append(row)

    async def flush(self) -> None:
        while self.pending:
            batch, self.pending = self.pending[: self.batch_size], self.pending[self.batch_size :]
            rows = [{k: v for k, v in row.items() if k != "links"} for row in batch]
            links_by_url = {
                normalise_url(row["url"]): internal_link_urls(row["url"], row["links"])
                for row in batch
                if "body_text" in row
            }
            try:
                async with unit_of_work() as db:
                    saved = await site_page_service.save_many(
                        db,
                        self.user_id,
                        self.site_id,
                        SitePageBatchRequest.model_validate({"pages": rows}),
                        crawl_job_id=self.job_id,
                        links_by_url=links_by_url,
                    )
            except Exception as e:
                self.save_failed = True
                log.error("crawler.save_failed", site_id=self.site_id, error=str(e))
                continue
            self.stored += saved.pages
            self.versions += saved.versions
            self.linked.extend(
                {"url": row["url"], "links": row["links"]} for row in batch if row.get("links")
            )

    async def heartbeat(self, fetched: int, queued: int, discovered: int) -> bool:
        if time.monotonic() - self._last_beat < self.heartbeat_seconds:
            return False
        self._last_beat = time.monotonic()
        try:
            async with unit_of_work() as db:
                beat = await crawl_job_service.beat(
                    db,
                    self.site_id,
                    self.job_id,
                    CrawlJobUpdateRequest(fetched=fetched, queued=queued, discovered=discovered),
                )
        except Exception as e:
            log.warning("crawler.heartbeat_failed", job_id=self.job_id, error=str(e))
            return False
        self.stop_requested = beat.stop
        return beat.stop

    async def start_sweep(self, crawled_before) -> bool:
        try:
            async with unit_of_work() as db:
                await site_page_service.start_visit_sweep(db, self.site_id, crawled_before)
            return True
        except Exception as e:
            log.warning("crawler.sweep_failed", site_id=self.site_id, error=str(e))
            return False

    async def prune(self) -> int:
        async with unit_of_work() as db:
            return (
                await site_page_service.prune(db, self.user_id, self.site_id, self.job_id)
            ).deleted

    async def settle_graph(self) -> tuple[list[str], list[str]]:
        notes: list[str] = []
        unresolved: set[str] = set()
        try:
            for start in range(0, len(self.linked), OUTLINK_BATCH):
                async with unit_of_work() as db:
                    res = await site_page_service.save_outlinks(
                        db,
                        self.user_id,
                        self.site_id,
                        SitePageOutlinksRequest.model_validate(
                            {"pages": self.linked[start : start + OUTLINK_BATCH]}
                        ),
                    )
                unresolved.update(res.unresolved)
        except Exception as e:
            notes.append(f"The links between pages could not be saved ({e}).")
        try:
            async with unit_of_work() as db:
                await site_page_service.rebuild_graph(db, self.site_id)
        except Exception as e:
            notes.append(f"The link graph could not be rebuilt ({e}).")
        return sorted(unresolved), notes

    async def settle(self, body: CrawlJobUpdateRequest) -> None:
        async with unit_of_work() as db:
            await crawl_job_service.settle(db, self.user_id, self.site_id, self.job_id, body)

    async def save_render(
        self, page_id: str, content_hash: str | None, device: str, facts: dict
    ) -> None:
        try:
            async with unit_of_work() as db:
                await page_render_service.save_page_render(
                    db,
                    self.user_id,
                    self.site_id,
                    PageRenderCreateRequest.model_validate(
                        {
                            **facts,
                            "page_id": page_id,
                            "device": device,
                            "rendered_from_hash": content_hash,
                        }
                    ),
                )
        except Exception as e:
            log.warning("crawler.render_save_failed", page_id=page_id, error=str(e))

    async def save_crawl_renders(self, renders: list[dict]) -> int:
        if not renders:
            return 0
        async with unit_of_work() as db:
            ids = await site_pages.ids_by_urls(db, self.site_id, [r["url"] for r in renders])
        saved = 0
        for render in renders:
            page_id = ids.get(render["url"])
            if page_id is None:
                continue
            await self.save_render(
                page_id, render["content_hash"], render["facts"]["device"], render["facts"]
            )
            saved += 1
        return saved

    async def due_renders(self, device: str, limit: int):
        async with unit_of_work() as db:
            return await page_render_service.due_sample(db, self.site_id, device, limit)
