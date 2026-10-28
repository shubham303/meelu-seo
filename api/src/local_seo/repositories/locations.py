from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.local_seo.models.location import LocalLocation


class LocalLocationRepository:
    ID_PREFIX = "lcl"

    async def get(self, db: AsyncSession, site_id: str, location_id: str) -> LocalLocation | None:
        result = await db.execute(
            select(LocalLocation)
            .where(LocalLocation.site_id == site_id, LocalLocation.id == location_id)
            .limit(1)
        )
        return result.scalars().first()

    async def get_by_gbp_name(
        self, db: AsyncSession, site_id: str, gbp_name: str
    ) -> LocalLocation | None:
        result = await db.execute(
            select(LocalLocation)
            .where(LocalLocation.site_id == site_id, LocalLocation.gbp_name == gbp_name)
            .limit(1)
        )
        return result.scalars().first()

    async def list_for_site(self, db: AsyncSession, site_id: str) -> list[LocalLocation]:
        result = await db.execute(
            select(LocalLocation)
            .where(LocalLocation.site_id == site_id)
            .order_by(LocalLocation.seq.asc())
        )
        return list(result.scalars().all())

    async def list_scheduled(self, db: AsyncSession) -> list[LocalLocation]:
        result = await db.execute(select(LocalLocation).where(LocalLocation.scan_schedule != "off"))
        return list(result.scalars().all())

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> LocalLocation:
        now = datetime.now(UTC)
        row = LocalLocation(
            id=uid(self.ID_PREFIX),
            user_id=user_id,
            site_id=site_id,
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return row

    async def update(
        self, db: AsyncSession, row: LocalLocation, values: dict[str, Any]
    ) -> LocalLocation:
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return row

    async def delete(self, db: AsyncSession, row: LocalLocation) -> None:
        await db.delete(row)
        await db.flush()


local_locations = LocalLocationRepository()
