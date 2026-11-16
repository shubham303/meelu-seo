from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.site_pages.models.site_page_version import SitePageVersion
from src.site_pages.schemas.versions import (
    REMOVED,
    VERSIONED_FIELDS,
    SitePageVersionFilters,
    SitePageVersionRecord,
)

INSERT_BATCH = 500


@dataclass
class LatestPageVersion:
    state: dict[str, Any]
    removed: bool


class SitePageVersionRepository:
    ID_PREFIX = "spv"

    async def latest_by_url(
        self, db: AsyncSession, site_id: str, urls: list[str]
    ) -> dict[str, LatestPageVersion]:
        if not urls:
            return {}
        columns = [getattr(SitePageVersion, name) for name in VERSIONED_FIELDS]
        rows = await db.execute(
            select(SitePageVersion.url, SitePageVersion.changed_fields, *columns)
            .where(SitePageVersion.site_id == site_id, SitePageVersion.url.in_(urls))
            .distinct(SitePageVersion.url)
            .order_by(
                SitePageVersion.url,
                SitePageVersion.captured_at.desc(),
                SitePageVersion.seq.desc(),
            )
        )
        return {
            row.url: LatestPageVersion(
                state={name: getattr(row, name) for name in VERSIONED_FIELDS},
                removed=REMOVED in row.changed_fields,
            )
            for row in rows
        }

    async def last_captured_by_page(self, db: AsyncSession, site_id: str) -> dict[str, datetime]:
        rows = await db.execute(
            select(SitePageVersion.page_id, func.max(SitePageVersion.captured_at))
            .where(SitePageVersion.site_id == site_id, SitePageVersion.page_id.is_not(None))
            .group_by(SitePageVersion.page_id)
        )
        return {page_id: captured for page_id, captured in rows}

    async def attach_to_page(
        self, db: AsyncSession, site_id: str, page_ids_by_url: dict[str, str]
    ) -> None:
        for url, page_id in page_ids_by_url.items():
            await db.execute(
                update(SitePageVersion)
                .where(
                    SitePageVersion.site_id == site_id,
                    SitePageVersion.url == url,
                    SitePageVersion.page_id.is_(None),
                )
                .values(page_id=page_id)
            )

    async def insert_many(
        self, db: AsyncSession, user_id: str, site_id: str, rows: list[dict[str, Any]]
    ) -> int:
        if not rows:
            return 0
        now = datetime.now(UTC)
        values = [
            {
                **row,
                "id": uid(self.ID_PREFIX),
                "user_id": user_id,
                "site_id": site_id,
                "created_at": now,
                "updated_at": now,
            }
            for row in rows
        ]
        for start in range(0, len(values), INSERT_BATCH):
            await db.execute(
                pg_insert(SitePageVersion).values(values[start : start + INSERT_BATCH])
            )
        return len(values)

    async def get(
        self, db: AsyncSession, site_id: str, version_id: str
    ) -> SitePageVersionRecord | None:
        row = (
            await db.execute(
                select(SitePageVersion).where(
                    SitePageVersion.site_id == site_id, SitePageVersion.id == version_id
                )
            )
        ).scalar_one_or_none()
        return None if row is None else SitePageVersionRecord.model_validate(row)

    def _conditions(self, site_id: str, f: SitePageVersionFilters) -> list:
        conds = [SitePageVersion.site_id == site_id]
        if f.page_id:
            conds.append(SitePageVersion.page_id == f.page_id)
        if f.url:
            conds.append(SitePageVersion.url == f.url)
        if f.changed_field:
            conds.append(SitePageVersion.changed_fields.any(f.changed_field))
        if f.since is not None:
            conds.append(SitePageVersion.captured_at >= f.since)
        if f.until is not None:
            conds.append(SitePageVersion.captured_at < f.until)
        return conds

    async def list_filtered(
        self,
        db: AsyncSession,
        site_id: str,
        f: SitePageVersionFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[SitePageVersionRecord]:
        conds = self._conditions(site_id, f)
        total = (
            await db.execute(select(func.count()).select_from(SitePageVersion).where(*conds))
        ).scalar_one()
        rows = (
            (
                await db.execute(
                    select(SitePageVersion)
                    .where(*conds)
                    .order_by(SitePageVersion.captured_at.desc(), SitePageVersion.id.desc())
                    .offset(paging.offset)
                    .limit(paging.page_size)
                )
            )
            .scalars()
            .all()
        )
        return PaginatedApiResponse[SitePageVersionRecord](
            data=[SitePageVersionRecord.model_validate(r) for r in rows],
            pagination=PaginationService.build_pagination_meta(
                total, paging.page, paging.page_size
            ),
        )


site_page_versions = SitePageVersionRepository()
