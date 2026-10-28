from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.local_seo.models.review import LocalReview
from src.local_seo.schemas import ReviewResponse

SYNCED = ("rating", "text", "reviewer", "posted_at", "reply", "replied_at")


class LocalReviewRepository:
    ID_PREFIX = "lcv"

    async def get(self, db: AsyncSession, site_id: str, review_id: str) -> LocalReview | None:
        result = await db.execute(
            select(LocalReview)
            .where(LocalReview.site_id == site_id, LocalReview.id == review_id)
            .limit(1)
        )
        return result.scalars().first()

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
        stmt = pg_insert(LocalReview).values(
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
            constraint="local_review_location_gbp_key",
            set_={**{c: getattr(stmt.excluded, c) for c in SYNCED}, "updated_at": now},
        )
        await db.execute(stmt)
        return len(rows)

    async def list_for_location(self, db: AsyncSession, location_id: str) -> list[LocalReview]:
        result = await db.execute(
            select(LocalReview)
            .where(LocalReview.location_id == location_id)
            .order_by(LocalReview.posted_at.desc().nulls_last())
        )
        return list(result.scalars().all())

    async def list_paged(
        self,
        db: AsyncSession,
        location_id: str,
        paging: PaginationParams,
        unanswered: bool | None,
        max_rating: int | None,
        min_rating: int | None,
        sentiment: str | None,
        topic: str | None,
        search: str | None,
    ) -> PaginatedApiResponse[ReviewResponse]:
        query = select(LocalReview).where(LocalReview.location_id == location_id)
        if unanswered is True:
            query = query.where(LocalReview.reply.is_(None))
        if unanswered is False:
            query = query.where(LocalReview.reply.is_not(None))
        if max_rating is not None:
            query = query.where(LocalReview.rating <= max_rating)
        if min_rating is not None:
            query = query.where(LocalReview.rating >= min_rating)
        if sentiment:
            query = query.where(LocalReview.sentiment == sentiment)
        if topic:
            query = query.where(LocalReview.topics.contains([topic]))
        if search:
            query = query.where(LocalReview.text.ilike(f"%{search}%"))
        return await PaginationService.paginate_query(
            db,
            query.order_by(LocalReview.posted_at.desc().nulls_last(), LocalReview.seq.desc()),
            page=paging.page,
            page_size=paging.page_size,
            response_model=ReviewResponse,
        )

    async def unlabelled(self, db: AsyncSession, location_id: str, limit: int) -> list[LocalReview]:
        result = await db.execute(
            select(LocalReview)
            .where(
                LocalReview.location_id == location_id,
                LocalReview.labelled_at.is_(None),
                LocalReview.text.is_not(None),
            )
            .order_by(LocalReview.posted_at.desc().nulls_last())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def last_posted(self, db: AsyncSession, location_id: str) -> datetime | None:
        result = await db.execute(
            select(func.max(LocalReview.posted_at)).where(LocalReview.location_id == location_id)
        )
        return result.scalar_one_or_none()

    async def update(
        self, db: AsyncSession, row: LocalReview, values: dict[str, Any]
    ) -> LocalReview:
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return row


local_reviews = LocalReviewRepository()
