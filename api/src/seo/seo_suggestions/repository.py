from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.seo.seo_suggestions.constants import SUGGESTION_ID_PREFIX
from src.seo.seo_suggestions.models.seo_suggestion import SeoSuggestion
from src.seo.seo_suggestions.schemas import SuggestionFilters, SuggestionRecord


class SeoSuggestionRepository:
    async def get(
        self, db: AsyncSession, site_id: str, suggestion_id: str
    ) -> SuggestionRecord | None:
        row = await db.scalar(
            select(SeoSuggestion).where(
                SeoSuggestion.site_id == site_id, SeoSuggestion.id == suggestion_id
            )
        )
        return None if row is None else SuggestionRecord.model_validate(row)

    async def get_by_fingerprint(
        self, db: AsyncSession, site_id: str, fingerprint: str
    ) -> SuggestionRecord | None:
        row = await db.scalar(
            select(SeoSuggestion).where(
                SeoSuggestion.site_id == site_id, SeoSuggestion.fingerprint == fingerprint
            )
        )
        return None if row is None else SuggestionRecord.model_validate(row)

    async def list(
        self,
        db: AsyncSession,
        site_id: str,
        filters: SuggestionFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[SuggestionRecord]:
        query = select(SeoSuggestion).where(SeoSuggestion.site_id == site_id)
        if filters.state:
            query = query.where(SeoSuggestion.state == filters.state)
        if filters.priority:
            query = query.where(SeoSuggestion.priority == filters.priority)
        if filters.kind:
            query = query.where(SeoSuggestion.kind == filters.kind)
        if filters.search:
            like = f"%{filters.search.strip()}%"
            query = query.where(
                or_(
                    SeoSuggestion.title.ilike(like),
                    SeoSuggestion.suggestion.ilike(like),
                    SeoSuggestion.keyword.ilike(like),
                    func.array_to_string(SeoSuggestion.urls, " ").ilike(like),
                )
            )
        return await PaginationService.paginate_query(
            db,
            query.order_by(SeoSuggestion.priority, SeoSuggestion.seq.desc()),
            paging.page,
            paging.page_size,
            SuggestionRecord,
        )

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> SuggestionRecord:
        now = datetime.now(UTC)
        row = SeoSuggestion(
            **values,
            id=uid(SUGGESTION_ID_PREFIX),
            user_id=user_id,
            site_id=site_id,
            created_at=now,
            updated_at=now,
        )
        db.add(row)
        await db.flush()
        return SuggestionRecord.model_validate(row)

    async def update(
        self, db: AsyncSession, site_id: str, suggestion_id: str, values: dict[str, Any]
    ) -> SuggestionRecord:
        row = await db.scalar(
            update(SeoSuggestion)
            .where(SeoSuggestion.site_id == site_id, SeoSuggestion.id == suggestion_id)
            .values(**values, updated_at=datetime.now(UTC))
            .returning(SeoSuggestion)
            .execution_options(populate_existing=True)
        )
        return SuggestionRecord.model_validate(row)

    async def delete(self, db: AsyncSession, site_id: str, suggestion_id: str) -> bool:
        result = await db.execute(
            delete(SeoSuggestion).where(
                SeoSuggestion.site_id == site_id, SeoSuggestion.id == suggestion_id
            )
        )
        return bool(result.rowcount)


seo_suggestions = SeoSuggestionRepository()
