import asyncio

from src.agent_schedule.constants import PAGE_EMBEDDINGS
from src.agent_schedule.waiting.service import waiting_service
from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.embed_worker.chunking import chunk_body, page_chunk
from src.embed_worker.embedding import passage_input
from src.site_pages.repositories.chunks import site_chunks
from src.site_pages.repositories.links import site_page_links
from src.site_pages.repositories.pages import site_pages
from src.site_pages.schemas import SitePageChunkSource
from src.sites.repository import sites
from src.subscription.access import background_ai_users

log = get_logger()

MAX_EMBED_ATTEMPTS = 3
MAX_ERROR_CHARS = 500
EMBED_BATCH = 32
MAX_EMBED_BATCHES = 4


class EmbedWorkerService:
    async def run_chunk_pass(self, page_batch: int) -> tuple[int, int]:
        async with unit_of_work() as db:
            await self._prune_unserved_chunks(db)
            owners = await background_ai_users(db)
        pages = chunks = 0
        failed: list[str] = []
        for _ in range(page_batch):
            page = None
            try:
                async with unit_of_work() as db:
                    claimed = await site_pages.claim_needing_chunks(db, owners, 1, tuple(failed))
                    if not claimed:
                        break
                    page = claimed[0]
                    anchors = await site_page_links.inbound_anchors_by_page_ids(db, [page.id])
                    chunks += await self._rechunk_page(db, page, anchors.get(page.id, []))
                    pages += 1
            except Exception as e:
                if page is None:
                    raise
                failed.append(page.id)
                log.error("embed_worker.chunk.page_failed", url=page.url, error=str(e))
        return pages, chunks

    async def run_embed_pass(self, embedder, model: str) -> int:
        done = 0
        embedded_sites: set[str] = set()
        for _ in range(MAX_EMBED_BATCHES):
            async with unit_of_work() as db:
                rows = await site_chunks.claim_pending_embeddings(
                    db, MAX_EMBED_ATTEMPTS, EMBED_BATCH
                )
                if not rows:
                    break
                titles = {
                    p.id: p.title
                    for p in await site_pages.list_by_ids(db, None, [r.page_id for r in rows])
                }
                inputs = [
                    passage_input(titles.get(r.page_id), r.heading_path, r.text) for r in rows
                ]
                try:
                    vectors = await asyncio.to_thread(embedder.embed, inputs)
                except Exception as e:
                    for r in rows:
                        await self._mark_chunk_failed(db, r.id, str(e))
                    continue
                for row, vector in zip(rows, vectors):
                    await site_chunks.write_embedding(db, row.id, row.from_hash, vector, model)
                touched = {row.page_id for row in rows}
                incomplete = await site_chunks.page_ids_with_unembedded(db, list(touched))
                await site_pages.clear_embed_state(db, list(touched - incomplete))
                done += len(rows)
                embedded_sites |= {row.site_id for row in rows}
        await self._wake_embedded(embedded_sites)
        return done

    async def _wake_embedded(self, site_ids: set[str]) -> None:
        if not site_ids:
            return
        async with unit_of_work() as db:
            for site in await sites.list_refs(db, ids=sorted(site_ids)):
                await waiting_service.wake_waiting(db, site.user_id, site.id, [PAGE_EMBEDDINGS])

    async def _rechunk_page(self, db, page: SitePageChunkSource, inbound_anchors: list[str]) -> int:
        source = {
            "title": page.title,
            "h1": page.h1,
            "meta_description": page.meta_description,
            "body_text": page.body_text,
            "inbound_anchors": inbound_anchors,
        }
        built = chunk_body(page.body_text, page.title)
        synthetic = page_chunk(source)
        chunks = ([synthetic] if synthetic else []) + built
        for i, c in enumerate(chunks):
            c["ordinal"] = i
        await site_chunks.replace_for_page(
            db, page.user_id, page.site_id, page.id, page.content_hash, chunks
        )
        await site_pages.mark_chunked(db, page.id, page.content_hash if chunks else None)
        return len(chunks)

    async def _prune_unserved_chunks(self, db) -> None:
        unserved = await site_pages.unserved_page_ids(db)
        if await site_chunks.delete_by_page_ids(db, unserved) > 0:
            await site_pages.clear_chunked_hash(db, unserved)

    async def _mark_chunk_failed(self, db, chunk_id: str, message: str) -> None:
        trimmed = message[:MAX_ERROR_CHARS]
        failed = await site_chunks.mark_embed_failed(db, chunk_id, trimmed)
        if failed is not None and failed[1] >= MAX_EMBED_ATTEMPTS:
            await site_pages.mark_embed_failed(db, failed[0], trimmed)


embed_worker_service = EmbedWorkerService()
