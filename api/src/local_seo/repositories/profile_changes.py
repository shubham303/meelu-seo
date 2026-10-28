from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.local_seo.models.profile_change import LocalProfileChange
from src.local_seo.schemas import ProfileChangeResponse


class LocalProfileChangeRepository:
    ID_PREFIX = "lcp"

    async def add_many(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        rows: list[dict[str, Any]],
    ) -> None:
        now = datetime.now(UTC)
        db.add_all(
            LocalProfileChange(
                id=uid(self.ID_PREFIX),
                user_id=user_id,
                site_id=site_id,
                location_id=location_id,
                detected_at=now,
                created_at=now,
                updated_at=now,
                **row,
            )
            for row in rows
        )
        await db.flush()

    async def list_paged(
        self, db: AsyncSession, location_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ProfileChangeResponse]:
        return await PaginationService.paginate_query(
            db,
            select(LocalProfileChange)
            .where(LocalProfileChange.location_id == location_id)
            .order_by(LocalProfileChange.seq.desc()),
            page=paging.page,
            page_size=paging.page_size,
            response_model=ProfileChangeResponse,
        )

    async def unseen_google(self, db: AsyncSession, location_id: str) -> list[LocalProfileChange]:
        result = await db.execute(
            select(LocalProfileChange)
            .where(
                LocalProfileChange.location_id == location_id,
                LocalProfileChange.made_by == "google",
                LocalProfileChange.seen_at.is_(None),
            )
            .order_by(LocalProfileChange.seq.desc())
        )
        return list(result.scalars().all())

    async def count_unseen_google(self, db: AsyncSession, location_id: str) -> int:
        result = await db.execute(
            select(func.count()).where(
                LocalProfileChange.location_id == location_id,
                LocalProfileChange.made_by == "google",
                LocalProfileChange.seen_at.is_(None),
            )
        )
        return int(result.scalar_one())

    async def mark_seen(self, db: AsyncSession, location_id: str) -> int:
        result = await db.execute(
            update(LocalProfileChange)
            .where(
                LocalProfileChange.location_id == location_id,
                LocalProfileChange.seen_at.is_(None),
            )
            .values(seen_at=datetime.now(UTC))
        )
        return int(result.rowcount or 0)


local_profile_changes = LocalProfileChangeRepository()
