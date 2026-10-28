from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.local_seo.models.metric_daily import LocalMetricDaily

VALUE_COLUMNS = (
    "impressions_desktop_maps",
    "impressions_desktop_search",
    "impressions_mobile_maps",
    "impressions_mobile_search",
    "calls",
    "directions",
    "website_clicks",
    "messages",
    "bookings",
)


class LocalMetricRepository:
    ID_PREFIX = "lcm"

    async def upsert_many(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        rows: list[dict[str, Any]],
    ) -> int:
        if not rows:
            return 0
        now = datetime.now(UTC)
        stmt = pg_insert(LocalMetricDaily).values(
            [
                {
                    "id": uid(self.ID_PREFIX),
                    "user_id": user_id,
                    "site_id": site_id,
                    "location_id": location_id,
                    "created_at": now,
                    "updated_at": now,
                    **row,
                }
                for row in rows
            ]
        )
        stmt = stmt.on_conflict_do_update(
            constraint="local_metric_daily_location_day_key",
            set_={**{c: getattr(stmt.excluded, c) for c in VALUE_COLUMNS}, "updated_at": now},
        )
        await db.execute(stmt)
        return len(rows)

    async def list_since(
        self, db: AsyncSession, location_id: str, since: date
    ) -> list[LocalMetricDaily]:
        result = await db.execute(
            select(LocalMetricDaily)
            .where(LocalMetricDaily.location_id == location_id, LocalMetricDaily.day >= since)
            .order_by(LocalMetricDaily.day.asc())
        )
        return list(result.scalars().all())

    async def last_day(self, db: AsyncSession, location_id: str) -> date | None:
        result = await db.execute(
            select(func.max(LocalMetricDaily.day)).where(
                LocalMetricDaily.location_id == location_id
            )
        )
        return result.scalar_one_or_none()


local_metrics = LocalMetricRepository()
