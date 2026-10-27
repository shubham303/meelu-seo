from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.reports.service import report_service
from src.seo.seo_suggestions.constants import (
    REASON_ONLY_WHEN_REJECTED,
    REPORT_NOT_FOUND,
    SUGGESTION_NOT_FOUND,
)
from src.seo.seo_suggestions.repository import seo_suggestions
from src.seo.seo_suggestions.schemas import (
    SuggestionCreateRequest,
    SuggestionDeleted,
    SuggestionFilters,
    SuggestionRecord,
    SuggestionUpdateRequest,
)


class SeoSuggestionService:
    async def list(
        self,
        db: AsyncSession,
        site_id: str,
        filters: SuggestionFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[SuggestionRecord]:
        return await seo_suggestions.list(db, site_id, filters, paging)

    async def get(self, db: AsyncSession, site_id: str, suggestion_id: str) -> SuggestionRecord:
        record = await seo_suggestions.get(db, site_id, suggestion_id)
        if record is None:
            raise HTTPException(404, SUGGESTION_NOT_FOUND)
        return record

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, body: SuggestionCreateRequest
    ) -> SuggestionRecord:
        if body.report_id:
            await self._require_report(db, user_id, site_id, body.report_id)
        return await seo_suggestions.create(db, user_id, site_id, body)

    async def update(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        suggestion_id: str,
        body: SuggestionUpdateRequest,
    ) -> SuggestionRecord:
        current = await self.get(db, site_id, suggestion_id)
        values = body.changes()
        state = values.get("state", current.state)
        if state != "rejected":
            if values.get("rejection_reason"):
                raise HTTPException(400, REASON_ONLY_WHEN_REJECTED)
            values["rejection_reason"] = None
        if values.get("report_id"):
            await self._require_report(db, user_id, site_id, values["report_id"])
        return await seo_suggestions.update(db, site_id, suggestion_id, values)

    async def delete(self, db: AsyncSession, site_id: str, suggestion_id: str) -> SuggestionDeleted:
        if not await seo_suggestions.delete(db, site_id, suggestion_id):
            raise HTTPException(404, SUGGESTION_NOT_FOUND)
        return SuggestionDeleted(id=suggestion_id)

    async def _require_report(
        self, db: AsyncSession, user_id: str, site_id: str, report_id: str
    ) -> None:
        try:
            await report_service.get_report(db, user_id, site_id, report_id)
        except HTTPException:
            raise HTTPException(400, REPORT_NOT_FOUND)


seo_suggestion_service = SeoSuggestionService()
