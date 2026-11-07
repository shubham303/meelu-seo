from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.page_renders.repository import site_page_renders
from src.page_renders.schemas import (
    PageRenderCreateRequest,
    PageRenderRecord,
    RenderCandidateRecord,
    RenderCountsRecord,
    RenderStatusRecord,
)
from src.site_pages.llm_extraction.repository import site_page_llm_extractions
from src.site_pages.repositories.pages import site_pages
from src.site_pages.schemas import RenderEligiblePage
from src.sites.service import site_service

SAMPLE_PER_PAGE_TYPE = 10


class PageRenderService:
    async def status(
        self, db: AsyncSession, user_id: str, site_id: str, device: str
    ) -> RenderStatusRecord:
        target = await site_service.get(db, user_id, site_id)
        counts = await self._counts(db, target.id, device)
        return RenderStatusRecord(
            site_id=target.id,
            device=device,
            rendered_pages=counts.rendered,
            eligible_pages=counts.eligible,
            pending_pages=counts.pending,
            last_rendered_at=counts.last_rendered_at,
        )

    async def due_sample(
        self, db: AsyncSession, site_id: str, device: str, limit: int
    ) -> list[RenderCandidateRecord]:
        candidates = await self._candidates(db, site_id, device)
        return [
            c for c in candidates if c.content_hash is None or c.rendered_from_hash != c.content_hash
        ][:limit]

    async def save_page_render(
        self, db: AsyncSession, user_id: str, site_id: str, body: PageRenderCreateRequest
    ) -> PageRenderRecord:
        await site_service.get(db, user_id, site_id)
        if not await site_pages.exists(db, site_id, body.page_id):
            raise HTTPException(404, f"No page {body.page_id} for this website.")
        return await site_page_renders.upsert(db, user_id, site_id, body)

    async def get_page_render(
        self, db: AsyncSession, user_id: str, site_id: str, page_id: str, device: str
    ) -> PageRenderRecord:
        await site_service.get(db, user_id, site_id)
        found = await site_page_renders.get(db, site_id, page_id, device)
        if found is None:
            raise HTTPException(404, f"Page {page_id} has not been rendered on {device}.")
        return found

    async def delete_page_render(
        self, db: AsyncSession, user_id: str, site_id: str, page_id: str, device: str
    ) -> None:
        await site_service.get(db, user_id, site_id)
        if not await site_page_renders.delete(db, site_id, page_id, device):
            raise HTTPException(404, f"Page {page_id} has not been rendered on {device}.")

    async def _candidates(
        self, db: AsyncSession, site_id: str, device: str
    ) -> list[RenderCandidateRecord]:
        eligible = await site_pages.list_render_eligible(db, site_id)
        ids = [p.id for p in eligible]
        types = await site_page_llm_extractions.page_types_by_page_ids(db, site_id, ids)
        rendered = await site_page_renders.rendered_hashes_by_page_ids(db, site_id, device, ids)
        eligible = self._sample(eligible, types)
        return [
            RenderCandidateRecord(
                page_id=p.id,
                url=p.url,
                page_type=types.get(p.id),
                content_hash=p.content_hash,
                rendered_from_hash=rendered.get(p.id),
            )
            for p in eligible
        ]

    def _sample(
        self, pages: list[RenderEligiblePage], types: dict[str, str | None]
    ) -> list[RenderEligiblePage]:
        by_type: dict[str | None, list[RenderEligiblePage]] = {}
        for p in pages:
            by_type.setdefault(types.get(p.id), []).append(p)
        kept: set[str] = set()
        for group in by_type.values():
            ranked = sorted(
                group,
                key=lambda p: (p.depth is None, p.depth or 0, -p.inlinks, p.url),
            )
            kept.update(p.id for p in ranked[:SAMPLE_PER_PAGE_TYPE])
        return [p for p in pages if p.id in kept]

    async def _counts(self, db: AsyncSession, site_id: str, device: str) -> RenderCountsRecord:
        rendered, last = await site_page_renders.rendered_summary(db, site_id, device)
        eligible = await site_pages.list_render_eligible(db, site_id)
        fresh = await site_page_renders.rendered_hashes_by_page_ids(
            db, site_id, device, [p.id for p in eligible], ok_only=True
        )
        pending = sum(
            1 for p in eligible if p.content_hash is None or fresh.get(p.id) != p.content_hash
        )
        return RenderCountsRecord(
            rendered=rendered, eligible=len(eligible), pending=pending, last_rendered_at=last
        )


page_render_service = PageRenderService()
