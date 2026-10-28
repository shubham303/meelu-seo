from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.local_seo.models.scan import LocalScan
from src.local_seo.schemas import ScanResponse

ACTIVE = ("queued", "running")


class LocalScanRepository:
    ID_PREFIX = "lcs"

    async def get(self, db: AsyncSession, site_id: str, scan_id: str) -> LocalScan | None:
        result = await db.execute(
            select(LocalScan).where(LocalScan.site_id == site_id, LocalScan.id == scan_id).limit(1)
        )
        return result.scalars().first()

    async def get_by_id(self, db: AsyncSession, scan_id: str) -> LocalScan | None:
        result = await db.execute(select(LocalScan).where(LocalScan.id == scan_id).limit(1))
        return result.scalars().first()

    async def active(self, db: AsyncSession, location_id: str, keyword: str) -> LocalScan | None:
        result = await db.execute(
            select(LocalScan)
            .where(
                LocalScan.location_id == location_id,
                LocalScan.keyword == keyword,
                LocalScan.status.in_(ACTIVE),
            )
            .limit(1)
        )
        return result.scalars().first()

    async def list_paged(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str | None,
        keyword_id: str | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[ScanResponse]:
        query = select(LocalScan).where(LocalScan.site_id == site_id)
        if location_id:
            query = query.where(LocalScan.location_id == location_id)
        if keyword_id:
            query = query.where(LocalScan.keyword_id == keyword_id)
        return await PaginationService.paginate_query(
            db,
            query.order_by(LocalScan.seq.desc()),
            page=paging.page,
            page_size=paging.page_size,
            response_model=ScanResponse,
        )

    async def latest_by_keyword(
        self, db: AsyncSession, location_id: str, finished_only: bool = False
    ) -> dict[str, LocalScan]:
        query = select(LocalScan).where(
            LocalScan.location_id == location_id, LocalScan.keyword_id.is_not(None)
        )
        if finished_only:
            query = query.where(LocalScan.status == "done")
        result = await db.execute(
            query.distinct(LocalScan.keyword_id).order_by(
                LocalScan.keyword_id, LocalScan.seq.desc()
            )
        )
        return {row.keyword_id: row for row in result.scalars().all() if row.keyword_id}

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> LocalScan:
        now = datetime.now(UTC)
        row = LocalScan(
            id=uid(self.ID_PREFIX),
            user_id=user_id,
            site_id=site_id,
            status="queued",
            progress={},
            started_at=now,
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return row

    async def update(self, db: AsyncSession, row: LocalScan, values: dict[str, Any]) -> LocalScan:
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return row

    async def fail_active_before(self, db: AsyncSession, cutoff: datetime, error: str) -> None:
        await db.execute(
            update(LocalScan)
            .where(LocalScan.status.in_(ACTIVE), LocalScan.started_at < cutoff)
            .values(status="error", error=error, finished_at=datetime.now(UTC))
        )

    async def stop(self, db: AsyncSession, row: LocalScan) -> None:
        row.status = "stopped"
        row.finished_at = datetime.now(UTC)
        await db.flush()

    async def delete(self, db: AsyncSession, row: LocalScan) -> None:
        await db.delete(row)
        await db.flush()


local_scans = LocalScanRepository()
