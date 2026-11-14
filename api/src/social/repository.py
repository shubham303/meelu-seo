from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.social.models.social_linkedin_post import SocialLinkedinPost
from src.social.models.social_twitter_post import SocialTwitterPost
from src.social.schemas import LinkedinPost, TwitterPost

Row = TypeVar("Row", SocialTwitterPost, SocialLinkedinPost)
Record = TypeVar("Record", bound=BaseModel)


class PostRepository(Generic[Row, Record]):
    def __init__(self, model: type[Row], record: type[Record], prefix: str) -> None:
        self.model = model
        self.record = record
        self.prefix = prefix

    async def get(self, db: AsyncSession, site_id: str, post_id: str) -> Record | None:
        row = await db.scalar(
            select(self.model).where(self.model.site_id == site_id, self.model.id == post_id)
        )
        return None if row is None else self.record.model_validate(row)

    async def page(
        self, db: AsyncSession, site_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[Record]:
        query = (
            select(self.model)
            .where(self.model.site_id == site_id)
            .order_by(self.model.posted_at.desc(), self.model.id)
        )
        return await PaginationService.paginate_query(
            db, query, paging.page, paging.page_size, self.record
        )

    async def list_stale(
        self, db: AsyncSession, site_id: str, before: datetime, limit: int
    ) -> list[Record]:
        rows = await db.scalars(
            select(self.model)
            .where(
                self.model.site_id == site_id,
                or_(
                    self.model.metrics_refreshed_at.is_(None),
                    self.model.metrics_refreshed_at < before,
                ),
            )
            .order_by(
                self.model.metrics_refreshed_at.asc().nulls_first(), self.model.posted_at.desc()
            )
            .limit(limit)
        )
        return [self.record.model_validate(r) for r in rows]

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> Record:
        now = datetime.now(UTC)
        row = self.model(
            id=uid(self.prefix),
            user_id=user_id,
            site_id=site_id,
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return self.record.model_validate(row)

    async def update(self, db: AsyncSession, post_id: str, values: dict[str, Any]) -> Record:
        row = (
            await db.execute(
                update(self.model)
                .where(self.model.id == post_id)
                .values(**values, updated_at=datetime.now(UTC))
                .returning(self.model)
            )
        ).scalar_one()
        return self.record.model_validate(row)

    async def delete(self, db: AsyncSession, post_id: str) -> None:
        await db.execute(delete(self.model).where(self.model.id == post_id))
        await db.flush()


twitter_posts: PostRepository[SocialTwitterPost, TwitterPost] = PostRepository(
    SocialTwitterPost, TwitterPost, "tweet"
)
linkedin_posts: PostRepository[SocialLinkedinPost, LinkedinPost] = PostRepository(
    SocialLinkedinPost, LinkedinPost, "lipost"
)
