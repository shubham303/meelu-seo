from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.local_seo.models.scan_result import LocalScanResult


class LocalScanResultRepository:
    ID_PREFIX = "lcr"

    async def add_many(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        scan_id: str,
        rows: list[dict[str, Any]],
    ) -> None:
        now = datetime.now(UTC)
        db.add_all(
            LocalScanResult(
                id=uid(self.ID_PREFIX),
                user_id=user_id,
                site_id=site_id,
                scan_id=scan_id,
                created_at=now,
                updated_at=now,
                **row,
            )
            for row in rows
        )
        await db.flush()

    async def list_for_scan(self, db: AsyncSession, scan_id: str) -> list[LocalScanResult]:
        result = await db.execute(
            select(LocalScanResult)
            .where(LocalScanResult.scan_id == scan_id)
            .order_by(LocalScanResult.row, LocalScanResult.col, LocalScanResult.rank)
        )
        return list(result.scalars().all())

    async def list_for_scans(self, db: AsyncSession, scan_ids: list[str]) -> list[LocalScanResult]:
        if not scan_ids:
            return []
        result = await db.execute(
            select(LocalScanResult).where(LocalScanResult.scan_id.in_(scan_ids))
        )
        return list(result.scalars().all())


local_scan_results = LocalScanResultRepository()
