from typing import Any

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.fingerprint import fingerprint
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.seo.seo_suggestions.constants import (
    DUPLICATE_SUGGESTION,
    REASON_ONLY_WHEN_REJECTED,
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


def suggestion_fingerprint(kind: str, keyword: str | None, title: str, urls: list[str]) -> str:
    return fingerprint(kind, keyword or title, urls=urls)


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
        key = suggestion_fingerprint(body.kind, body.keyword, body.title, body.urls)
        await self._refuse_duplicate(db, site_id, key, None)
        try:
            async with db.begin_nested():
                return await seo_suggestions.create(
                    db, user_id, site_id, {**body.model_dump(), "fingerprint": key}
                )
        except IntegrityError:
            await self._refuse_duplicate(db, site_id, key, None)
            raise

    async def update(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        suggestion_id: str,
        body: SuggestionUpdateRequest,
    ) -> SuggestionRecord:
        current = await self.get(db, site_id, suggestion_id)
        values: dict[str, Any] = body.changes()
        state = values.get("state", current.state)
        if state != "rejected":
            if values.get("rejection_reason"):
                raise HTTPException(400, REASON_ONLY_WHEN_REJECTED)
            values["rejection_reason"] = None
        key = suggestion_fingerprint(
            values.get("kind", current.kind),
            values.get("keyword", current.keyword),
            values.get("title", current.title),
            values.get("urls", current.urls),
        )
        if key != current.fingerprint:
            await self._refuse_duplicate(db, site_id, key, suggestion_id)
            values["fingerprint"] = key
        return await seo_suggestions.update(db, site_id, suggestion_id, values)

    async def delete(self, db: AsyncSession, site_id: str, suggestion_id: str) -> SuggestionDeleted:
        if not await seo_suggestions.delete(db, site_id, suggestion_id):
            raise HTTPException(404, SUGGESTION_NOT_FOUND)
        return SuggestionDeleted(id=suggestion_id)

    async def _refuse_duplicate(
        self, db: AsyncSession, site_id: str, key: str, own_id: str | None
    ) -> None:
        existing = await seo_suggestions.get_by_fingerprint(db, site_id, key)
        if existing is not None and existing.id != own_id:
            raise HTTPException(
                409, DUPLICATE_SUGGESTION.format(id=existing.id, state=existing.state)
            )


seo_suggestion_service = SeoSuggestionService()
