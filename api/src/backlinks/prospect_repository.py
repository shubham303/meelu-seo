from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.backlinks.constants import PROSPECT_ID_PREFIX
from src.backlinks.models.site_backlink_prospect import SiteBacklinkProspect
from src.core.ids import uid


class ProspectRepository:
    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> SiteBacklinkProspect:
        row = SiteBacklinkProspect(
            id=uid(PROSPECT_ID_PREFIX), user_id=user_id, site_id=site_id, **values
        )
        db.add(row)
        await db.flush()
        await db.refresh(row)
        return row

    async def get(
        self, db: AsyncSession, site_id: str, prospect_id: str
    ) -> SiteBacklinkProspect | None:
        return await db.scalar(
            select(SiteBacklinkProspect).where(
                SiteBacklinkProspect.site_id == site_id, SiteBacklinkProspect.id == prospect_id
            )
        )

    async def get_by_domain(
        self, db: AsyncSession, site_id: str, domain: str
    ) -> SiteBacklinkProspect | None:
        return await db.scalar(
            select(SiteBacklinkProspect).where(
                SiteBacklinkProspect.site_id == site_id, SiteBacklinkProspect.domain == domain
            )
        )

    async def update(
        self, db: AsyncSession, row: SiteBacklinkProspect, values: dict[str, Any]
    ) -> SiteBacklinkProspect:
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        await db.refresh(row)
        return row

    async def delete(self, db: AsyncSession, row: SiteBacklinkProspect) -> None:
        await db.delete(row)
        await db.flush()

    async def list(
        self, db: AsyncSession, site_id: str, dismissed: bool | None, offset: int, limit: int
    ) -> tuple[list[SiteBacklinkProspect], int]:
        where = [SiteBacklinkProspect.site_id == site_id]
        if dismissed is not None:
            where.append(SiteBacklinkProspect.dismissed == dismissed)
        total = await db.scalar(
            select(func.count()).select_from(SiteBacklinkProspect).where(*where)
        )
        rows = await db.scalars(
            select(SiteBacklinkProspect)
            .where(*where)
            .order_by(SiteBacklinkProspect.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(rows), int(total or 0)

    async def dismiss(self, db: AsyncSession, site_id: str, domains: list[str]) -> list[str]:
        if not domains:
            return []
        rows = await db.scalars(
            update(SiteBacklinkProspect)
            .where(
                SiteBacklinkProspect.site_id == site_id, SiteBacklinkProspect.domain.in_(domains)
            )
            .values(dismissed=True, updated_at=datetime.now(UTC))
            .returning(SiteBacklinkProspect.domain)
        )
        return sorted(set(rows))


site_backlink_prospects = ProspectRepository()
