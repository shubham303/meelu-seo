from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.analytics.repositories.insights import analytics_insights
from src.analytics.schemas.insights import (
    InsightCreateRequest,
    InsightDeleted,
    InsightFilters,
    InsightRecord,
    InsightSaved,
    InsightUpdateRequest,
)
from src.core.fingerprint import fingerprint
from src.core.pagination import PaginatedApiResponse, PaginationParams

INSIGHT_NOT_FOUND = "No such insight on this website."
INSIGHT_SAVED = "Saved."
INSIGHT_ALREADY_SAVED = (
    "Already saved: an insight with the same kind, area, metric, period and event exists "
    "(id {id}, state {state}). It was not saved again."
)


class AnalyticsInsightService:
    def fingerprint(self, body: InsightCreateRequest) -> str:
        return fingerprint(
            body.kind,
            body.area,
            body.metric,
            body.period,
            body.event or "",
            body.event_date.isoformat() if body.event_date else "",
        )

    async def list(
        self,
        db: AsyncSession,
        site_id: str,
        filters: InsightFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[InsightRecord]:
        return await analytics_insights.page(db, site_id, filters, paging)

    async def get(self, db: AsyncSession, site_id: str, insight_id: str) -> InsightRecord:
        record = await analytics_insights.get(db, site_id, insight_id)
        if record is None:
            raise HTTPException(404, INSIGHT_NOT_FOUND)
        return record

    async def save(
        self, db: AsyncSession, user_id: str, site_id: str, body: InsightCreateRequest
    ) -> InsightSaved:
        key = self.fingerprint(body)
        existing = await analytics_insights.get_by_fingerprint(db, site_id, key)
        if existing is None:
            values = {**body.model_dump(), "fingerprint": key}
            try:
                async with db.begin_nested():
                    record = await analytics_insights.create(db, user_id, site_id, values)
                return InsightSaved(saved=True, message=INSIGHT_SAVED, insight=record)
            except IntegrityError:
                existing = await analytics_insights.get_by_fingerprint(db, site_id, key)
                if existing is None:
                    raise
        message = INSIGHT_ALREADY_SAVED.format(id=existing.id, state=existing.state)
        return InsightSaved(saved=False, message=message, insight=existing)

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, body: InsightCreateRequest
    ) -> InsightRecord:
        result = await self.save(db, user_id, site_id, body)
        if not result.saved:
            raise HTTPException(409, result.message)
        return result.insight

    async def update(
        self, db: AsyncSession, site_id: str, insight_id: str, body: InsightUpdateRequest
    ) -> InsightRecord:
        await self.get(db, site_id, insight_id)
        return await analytics_insights.update(db, site_id, insight_id, body.model_dump())

    async def delete(self, db: AsyncSession, site_id: str, insight_id: str) -> InsightDeleted:
        if not await analytics_insights.delete(db, site_id, insight_id):
            raise HTTPException(404, INSIGHT_NOT_FOUND)
        return InsightDeleted(id=insight_id)


analytics_insight_service = AnalyticsInsightService()
