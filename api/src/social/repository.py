from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.social.models.social_draft import SocialDraft as SocialDraftRow
from src.social.models.social_linkedin_post import SocialLinkedinPost
from src.social.models.social_reddit_post import SocialRedditPost
from src.social.models.social_twitter_post import SocialTwitterPost
from src.social.schemas import LinkedinPost, RedditPost, SocialDraft, TwitterPost

Row = TypeVar("Row", SocialTwitterPost, SocialLinkedinPost, SocialRedditPost)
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
reddit_posts: PostRepository[SocialRedditPost, RedditPost] = PostRepository(
    SocialRedditPost, RedditPost, "rdpost"
)


class DraftRepository:
    async def get(self, db: AsyncSession, site_id: str, draft_id: str) -> SocialDraft | None:
        row = await db.scalar(
            select(SocialDraftRow).where(
                SocialDraftRow.site_id == site_id, SocialDraftRow.id == draft_id
            )
        )
        return None if row is None else SocialDraft.model_validate(row)

    async def page(
        self, db: AsyncSession, site_id: str, state: str | None, paging: PaginationParams
    ) -> PaginatedApiResponse[SocialDraft]:
        query = select(SocialDraftRow).where(SocialDraftRow.site_id == site_id)
        if state is not None:
            query = query.where(SocialDraftRow.state == state)
        query = query.order_by(SocialDraftRow.updated_at.desc(), SocialDraftRow.id)
        return await PaginationService.paginate_query(
            db, query, paging.page, paging.page_size, SocialDraft
        )

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> SocialDraft:
        now = datetime.now(UTC)
        row = SocialDraftRow(
            id=uid("sdraft"),
            user_id=user_id,
            site_id=site_id,
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return SocialDraft.model_validate(row)

    async def update(self, db: AsyncSession, draft_id: str, values: dict[str, Any]) -> SocialDraft:
        row = (
            await db.execute(
                update(SocialDraftRow)
                .where(SocialDraftRow.id == draft_id)
                .values(**values, updated_at=datetime.now(UTC))
                .returning(SocialDraftRow)
            )
        ).scalar_one()
        return SocialDraft.model_validate(row)

    async def delete(self, db: AsyncSession, draft_id: str) -> None:
        await db.execute(delete(SocialDraftRow).where(SocialDraftRow.id == draft_id))
        await db.flush()


drafts = DraftRepository()
