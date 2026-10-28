from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.local_seo.models.search_term import LocalSearchTermMonthly
from src.local_seo.schemas import SearchTermResponse


class LocalSearchTermRepository:
    ID_PREFIX = "lct"

    async def upsert_many(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        month: date,
        rows: list[dict[str, Any]],
    ) -> int:
        if not rows:
            return 0
        now = datetime.now(UTC)
        stmt = pg_insert(LocalSearchTermMonthly).values(
            [
                {
                    "id": uid(self.ID_PREFIX),
                    "user_id": user_id,
                    "site_id": site_id,
                    "location_id": location_id,
                    "month": month,
                    "created_at": now,
                    "updated_at": now,
                    **row,
                }
                for row in rows
            ]
        )
        stmt = stmt.on_conflict_do_update(
            constraint="local_search_term_location_month_term_key",
            set_={
                "impressions": stmt.excluded.impressions,
                "below_threshold": stmt.excluded.below_threshold,
                "updated_at": now,
            },
        )
        await db.execute(stmt)
        return len(rows)

    async def list_paged(
        self, db: AsyncSession, location_id: str, month: date | None, paging: PaginationParams
    ) -> PaginatedApiResponse[SearchTermResponse]:
        query = select(LocalSearchTermMonthly).where(
            LocalSearchTermMonthly.location_id == location_id
        )
        if month is not None:
            query = query.where(LocalSearchTermMonthly.month == month)
        return await PaginationService.paginate_query(
            db,
            query.order_by(
                LocalSearchTermMonthly.month.desc(),
                LocalSearchTermMonthly.impressions.desc().nulls_last(),
                LocalSearchTermMonthly.term.asc(),
            ),
            page=paging.page,
            page_size=paging.page_size,
            response_model=SearchTermResponse,
        )

    async def last_month(self, db: AsyncSession, location_id: str) -> date | None:
        result = await db.execute(
            select(func.max(LocalSearchTermMonthly.month)).where(
                LocalSearchTermMonthly.location_id == location_id
            )
        )
        return result.scalar_one_or_none()


local_search_terms = LocalSearchTermRepository()
