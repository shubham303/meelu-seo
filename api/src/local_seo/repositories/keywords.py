from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.local_seo.models.keyword import LocalKeyword


class LocalKeywordRepository:
    ID_PREFIX = "lck"

    async def get(self, db: AsyncSession, site_id: str, keyword_id: str) -> LocalKeyword | None:
        result = await db.execute(
            select(LocalKeyword)
            .where(LocalKeyword.site_id == site_id, LocalKeyword.id == keyword_id)
            .limit(1)
        )
        return result.scalars().first()

    async def get_by_text(
        self, db: AsyncSession, location_id: str, text: str
    ) -> LocalKeyword | None:
        result = await db.execute(
            select(LocalKeyword)
            .where(LocalKeyword.location_id == location_id, LocalKeyword.text == text)
            .limit(1)
        )
        return result.scalars().first()

    async def list_for_location(self, db: AsyncSession, location_id: str) -> list[LocalKeyword]:
        result = await db.execute(
            select(LocalKeyword)
            .where(LocalKeyword.location_id == location_id)
            .order_by(LocalKeyword.seq.asc())
        )
        return list(result.scalars().all())

    async def list_by_ids(
        self, db: AsyncSession, site_id: str, ids: list[str]
    ) -> list[LocalKeyword]:
        if not ids:
            return []
        result = await db.execute(
            select(LocalKeyword).where(LocalKeyword.site_id == site_id, LocalKeyword.id.in_(ids))
        )
        return list(result.scalars().all())

    async def count(self, db: AsyncSession, location_id: str) -> int:
        result = await db.execute(
            select(func.count()).where(LocalKeyword.location_id == location_id)
        )
        return int(result.scalar_one())

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> LocalKeyword:
        now = datetime.now(UTC)
        row = LocalKeyword(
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
        self, db: AsyncSession, row: LocalKeyword, values: dict[str, Any]
    ) -> LocalKeyword:
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return row

    async def delete(self, db: AsyncSession, row: LocalKeyword) -> None:
        await db.delete(row)
        await db.flush()


local_keywords = LocalKeywordRepository()
