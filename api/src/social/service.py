from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.providers.errors import ProviderRequestError
from src.social import linkedin, twitter
from src.social.repository import linkedin_posts, twitter_posts
from src.social.schemas import (
    LinkedinPost,
    LinkedinPostCreate,
    Metrics,
    MetricsRefreshed,
    Platform,
    TwitterPost,
    TwitterPostCreate,
)
from src.social.shape import links_in

log = get_logger()

METRICS_FRESH_FOR = timedelta(minutes=15)
REFRESH_BATCH = 50
LIST_REFRESH_BATCH = 20
POST_NOT_FOUND = "No such post on this website."


def _metric_values(metrics: Metrics, fields: tuple[str, ...]) -> dict[str, int | None]:
    return {f: getattr(metrics, f) for f in fields}


TWITTER_FIELDS = ("impressions", "likes", "comments", "reposts", "quotes", "bookmarks")
LINKEDIN_FIELDS = ("likes",)


class SocialService:
    def __init__(self) -> None:
        self._refreshing: set[str] = set()

    async def publish_twitter(
        self, db: AsyncSession, user_id: str, site_id: str, body: TwitterPostCreate
    ) -> TwitterPost:
        connection = await twitter.account(db, user_id, site_id, body.connection_id)
        tweet_id = await twitter.publish(db, user_id, site_id, connection, body.text)
        post = await twitter_posts.create(
            db,
            user_id,
            site_id,
            {
                "connection_id": connection.id,
                "account_label": connection.label,
                "tweet_id": tweet_id,
                "text": body.text,
                "url": twitter.post_url(tweet_id) if tweet_id else None,
                "links": links_in(body.text),
                "posted_at": datetime.now(UTC),
                "metrics_error": None if tweet_id else "X did not return the post id.",
            },
        )
        await db.commit()
        log.info("social.published", platform="twitter", site_id=site_id, post_id=post.id)
        return post

    async def publish_linkedin(
        self, db: AsyncSession, user_id: str, site_id: str, body: LinkedinPostCreate
    ) -> LinkedinPost:
        connection = await linkedin.account(db, user_id, site_id, body.connection_id)
        author = await linkedin.author(db, user_id, site_id, connection)
        post_urn = await linkedin.publish(
            db, user_id, site_id, connection, author, body.text, body.visibility
        )
        post = await linkedin_posts.create(
            db,
            user_id,
            site_id,
            {
                "connection_id": connection.id,
                "account_label": connection.label,
                "author_urn": author,
                "post_urn": post_urn,
                "visibility": body.visibility,
                "text": body.text,
                "url": linkedin.post_url(post_urn) if post_urn else None,
                "links": links_in(body.text),
                "posted_at": datetime.now(UTC),
                "metrics_error": None if post_urn else "LinkedIn did not return the post id.",
            },
        )
        await db.commit()
        log.info("social.published", platform="linkedin", site_id=site_id, post_id=post.id)
        return post

    async def list_twitter(
        self, db: AsyncSession, site_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[TwitterPost]:
        return await twitter_posts.page(db, site_id, paging)

    async def list_linkedin(
        self, db: AsyncSession, site_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[LinkedinPost]:
        return await linkedin_posts.page(db, site_id, paging)

    async def get_twitter(self, db: AsyncSession, site_id: str, post_id: str) -> TwitterPost:
        post = await twitter_posts.get(db, site_id, post_id)
        if post is None:
            raise HTTPException(404, POST_NOT_FOUND)
        return post

    async def get_linkedin(self, db: AsyncSession, site_id: str, post_id: str) -> LinkedinPost:
        post = await linkedin_posts.get(db, site_id, post_id)
        if post is None:
            raise HTTPException(404, POST_NOT_FOUND)
        return post

    async def delete(
        self, db: AsyncSession, platform: Platform, site_id: str, post_id: str
    ) -> None:
        repo = twitter_posts if platform == "twitter" else linkedin_posts
        if await repo.get(db, site_id, post_id) is None:
            raise HTTPException(404, POST_NOT_FOUND)
        await repo.delete(db, post_id)

    def is_stale(self, post: TwitterPost | LinkedinPost) -> bool:
        refreshed = post.metrics_refreshed_at
        return refreshed is None or datetime.now(UTC) - refreshed > METRICS_FRESH_FOR

    async def refresh_twitter(
        self, db: AsyncSession, user_id: str, site_id: str, post: TwitterPost
    ) -> TwitterPost:
        if post.tweet_id is None:
            return post
        try:
            metrics = await twitter.metrics(db, user_id, site_id, post.connection_id, post.tweet_id)
        except (ValueError, ProviderRequestError) as exc:
            return await self._failed(db, "twitter", post.id, str(exc))
        updated = await twitter_posts.update(
            db,
            post.id,
            {
                **_metric_values(metrics, TWITTER_FIELDS),
                "metrics_refreshed_at": datetime.now(UTC),
                "metrics_error": None,
            },
        )
        await db.commit()
        return updated

    async def refresh_linkedin(
        self, db: AsyncSession, user_id: str, site_id: str, post: LinkedinPost
    ) -> LinkedinPost:
        if post.post_urn is None:
            return post
        try:
            metrics = await linkedin.metrics(
                db, user_id, site_id, post.connection_id, post.post_urn
            )
        except (ValueError, ProviderRequestError) as exc:
            return await self._failed(db, "linkedin", post.id, str(exc))
        updated = await linkedin_posts.update(
            db,
            post.id,
            {
                **_metric_values(metrics, LINKEDIN_FIELDS),
                "metrics_refreshed_at": datetime.now(UTC),
                "metrics_error": None,
            },
        )
        await db.commit()
        return updated

    async def refresh_stale(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        platform: Platform,
        limit: int = REFRESH_BATCH,
    ) -> MetricsRefreshed:
        before = datetime.now(UTC) - METRICS_FRESH_FOR
        refreshed = failed = 0
        if platform == "twitter":
            for t in await twitter_posts.list_stale(db, site_id, before, limit):
                after = await self.refresh_twitter(db, user_id, site_id, t)
                refreshed, failed = self._tally(after.metrics_error, refreshed, failed)
        else:
            for li in await linkedin_posts.list_stale(db, site_id, before, limit):
                done = await self.refresh_linkedin(db, user_id, site_id, li)
                refreshed, failed = self._tally(done.metrics_error, refreshed, failed)
        return MetricsRefreshed(platform=platform, refreshed=refreshed, failed=failed)

    async def refresh_in_background(
        self, user_id: str, site_id: str, platform: Platform, post_ids: list[str]
    ) -> None:
        wanted = [p for p in post_ids if p not in self._refreshing]
        self._refreshing.update(wanted)
        try:
            async with unit_of_work() as db:
                for post_id in wanted:
                    if platform == "twitter":
                        tweet = await twitter_posts.get(db, site_id, post_id)
                        if tweet is not None and self.is_stale(tweet):
                            await self.refresh_twitter(db, user_id, site_id, tweet)
                    else:
                        post = await linkedin_posts.get(db, site_id, post_id)
                        if post is not None and self.is_stale(post):
                            await self.refresh_linkedin(db, user_id, site_id, post)
        except Exception as exc:
            log.warning("social.background_refresh_failed", platform=platform, error=str(exc))
        finally:
            self._refreshing.difference_update(wanted)

    def stale_ids(self, posts: list[TwitterPost] | list[LinkedinPost]) -> list[str]:
        return [p.id for p in posts if self.is_stale(p)][:LIST_REFRESH_BATCH]

    async def _failed(
        self, db: AsyncSession, platform: Platform, post_id: str, error: str
    ) -> TwitterPost | LinkedinPost:
        log.info("social.metrics_failed", platform=platform, post_id=post_id, error=error)
        repo = twitter_posts if platform == "twitter" else linkedin_posts
        updated = await repo.update(
            db, post_id, {"metrics_refreshed_at": datetime.now(UTC), "metrics_error": error}
        )
        await db.commit()
        return updated

    def _tally(self, error: str | None, refreshed: int, failed: int) -> tuple[int, int]:
        return (refreshed, failed + 1) if error else (refreshed + 1, failed)


social_service = SocialService()
