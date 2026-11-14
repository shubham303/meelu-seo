from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.analytics.models.analytics_insights import AnalyticsInsight
from src.analytics.schemas.insights import InsightFilters, InsightRecord
from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService


class AnalyticsInsightRepository:
    async def get(self, db: AsyncSession, site_id: str, insight_id: str) -> InsightRecord | None:
        row = await db.scalar(
            select(AnalyticsInsight).where(
                AnalyticsInsight.site_id == site_id, AnalyticsInsight.id == insight_id
            )
        )
        return None if row is None else InsightRecord.model_validate(row)

    async def get_by_fingerprint(
        self, db: AsyncSession, site_id: str, fingerprint: str
    ) -> InsightRecord | None:
        row = await db.scalar(
            select(AnalyticsInsight).where(
                AnalyticsInsight.site_id == site_id, AnalyticsInsight.fingerprint == fingerprint
            )
        )
        return None if row is None else InsightRecord.model_validate(row)

    async def page(
        self,
        db: AsyncSession,
        site_id: str,
        filters: InsightFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[InsightRecord]:
        query = select(AnalyticsInsight).where(AnalyticsInsight.site_id == site_id)
        if filters.area:
            query = query.where(AnalyticsInsight.area == filters.area)
        if filters.kind:
            query = query.where(AnalyticsInsight.kind == filters.kind)
        if filters.state:
            query = query.where(AnalyticsInsight.state == filters.state)
        return await PaginationService.paginate_query(
            db,
            query.order_by(AnalyticsInsight.seq.desc()),
            paging.page,
            paging.page_size,
            InsightRecord,
        )

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> InsightRecord:
        now = datetime.now(UTC)
        row = AnalyticsInsight(
            id=uid("ins"),
            user_id=user_id,
            site_id=site_id,
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return InsightRecord.model_validate(row)

    async def update(
        self, db: AsyncSession, site_id: str, insight_id: str, values: dict[str, Any]
    ) -> InsightRecord:
        row = await db.scalar(
            update(AnalyticsInsight)
            .where(AnalyticsInsight.site_id == site_id, AnalyticsInsight.id == insight_id)
            .values(**values, updated_at=datetime.now(UTC))
            .returning(AnalyticsInsight)
            .execution_options(populate_existing=True)
        )
        return InsightRecord.model_validate(row)

    async def delete(self, db: AsyncSession, site_id: str, insight_id: str) -> bool:
        result = await db.execute(
            delete(AnalyticsInsight).where(
                AnalyticsInsight.site_id == site_id, AnalyticsInsight.id == insight_id
            )
        )
        return bool(result.rowcount)


analytics_insights = AnalyticsInsightRepository()
