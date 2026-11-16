from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.providers.errors import ProviderRequestError
from src.social import linkedin, reddit, twitter
from src.social.repository import (
    PostRepository,
    drafts,
    linkedin_posts,
    reddit_posts,
    twitter_posts,
)
from src.social.schemas import (
    LINKEDIN_MAX_CHARS,
    TWITTER_MAX_CHARS,
    LinkedinPost,
    LinkedinPostCreate,
    Metrics,
    MetricsRefreshed,
    Platform,
    RedditPost,
    RedditPostCreate,
    SocialDraft,
    SocialDraftCreate,
    SocialDraftPost,
    SocialDraftUpdate,
    TwitterPost,
    TwitterPostCreate,
)
from src.social.shape import links_in

log = get_logger()

METRICS_FRESH_FOR = timedelta(minutes=15)
REFRESH_BATCH = 50
LIST_REFRESH_BATCH = 20
POST_NOT_FOUND = "No such post on this website."
DRAFT_NOT_FOUND = "No such draft on this website."
DRAFT_DONE = "This draft was already posted or discarded."
NETWORK_LIMIT = {"twitter": TWITTER_MAX_CHARS, "linkedin": LINKEDIN_MAX_CHARS}
NETWORK_NAME = {"twitter": "X", "linkedin": "LinkedIn", "reddit": "Reddit"}

AnyPost = TwitterPost | LinkedinPost | RedditPost

TWITTER_FIELDS = ("impressions", "likes", "comments", "reposts", "quotes", "bookmarks")
LINKEDIN_FIELDS = ("likes",)
REDDIT_FIELDS = ("score", "comments")


def _metric_values(metrics: Metrics, fields: tuple[str, ...]) -> dict[str, int | None]:
    return {f: getattr(metrics, f) for f in fields}


def _repo(platform: Platform) -> PostRepository[Any, Any]:
    if platform == "twitter":
        return twitter_posts
    if platform == "linkedin":
        return linkedin_posts
    return reddit_posts


def _subreddit(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().removeprefix("/").removeprefix("r/").strip("/")
    return cleaned or None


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

    async def publish_reddit(
        self, db: AsyncSession, user_id: str, site_id: str, body: RedditPostCreate
    ) -> RedditPost:
        connection = await reddit.account(db, user_id, site_id, body.connection_id)
        reddit_id, url = await reddit.publish(
            db, user_id, site_id, connection, body.subreddit, body.title, body.text
        )
        post = await reddit_posts.create(
            db,
            user_id,
            site_id,
            {
                "connection_id": connection.id,
                "account_label": connection.label,
                "reddit_id": reddit_id,
                "subreddit": body.subreddit,
                "title": body.title,
                "text": body.text,
                "url": url,
                "links": links_in(body.text),
                "posted_at": datetime.now(UTC),
                "metrics_error": None if reddit_id else "Reddit did not return the post id.",
            },
        )
        await db.commit()
        log.info("social.published", platform="reddit", site_id=site_id, post_id=post.id)
        return post

    async def list_posts(
        self, db: AsyncSession, platform: Platform, site_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[Any]:
        return await _repo(platform).page(db, site_id, paging)

    async def get_post(
        self, db: AsyncSession, platform: Platform, site_id: str, post_id: str
    ) -> AnyPost:
        post = await _repo(platform).get(db, site_id, post_id)
        if post is None:
            raise HTTPException(404, POST_NOT_FOUND)
        return post

    async def delete(
        self, db: AsyncSession, platform: Platform, site_id: str, post_id: str
    ) -> None:
        repo = _repo(platform)
        if await repo.get(db, site_id, post_id) is None:
            raise HTTPException(404, POST_NOT_FOUND)
        await repo.delete(db, post_id)

    def is_stale(self, post: AnyPost) -> bool:
        refreshed = post.metrics_refreshed_at
        return refreshed is None or datetime.now(UTC) - refreshed > METRICS_FRESH_FOR

    async def refresh(
        self, db: AsyncSession, user_id: str, site_id: str, platform: Platform, post: Any
    ) -> AnyPost:
        try:
            if platform == "twitter":
                if post.tweet_id is None:
                    return post
                metrics = await twitter.metrics(
                    db, user_id, site_id, post.connection_id, post.tweet_id
                )
                fields = TWITTER_FIELDS
            elif platform == "linkedin":
                if post.post_urn is None:
                    return post
                metrics = await linkedin.metrics(
                    db, user_id, site_id, post.connection_id, post.post_urn
                )
                fields = LINKEDIN_FIELDS
            else:
                if post.reddit_id is None:
                    return post
                metrics = await reddit.metrics(
                    db, user_id, site_id, post.connection_id, post.reddit_id
                )
                fields = REDDIT_FIELDS
        except (ValueError, ProviderRequestError) as exc:
            return await self._failed(db, platform, post.id, str(exc))
        updated = await _repo(platform).update(
            db,
            post.id,
            {
                **_metric_values(metrics, fields),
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
        for post in await _repo(platform).list_stale(db, site_id, before, limit):
            after = await self.refresh(db, user_id, site_id, platform, post)
            refreshed, failed = self._tally(after.metrics_error, refreshed, failed)
        return MetricsRefreshed(platform=platform, refreshed=refreshed, failed=failed)

    async def refresh_in_background(
        self, user_id: str, site_id: str, platform: Platform, post_ids: list[str]
    ) -> None:
        wanted = [p for p in post_ids if p not in self._refreshing]
        self._refreshing.update(wanted)
        try:
            async with unit_of_work() as db:
                for post_id in wanted:
                    post = await _repo(platform).get(db, site_id, post_id)
                    if post is not None and self.is_stale(post):
                        await self.refresh(db, user_id, site_id, platform, post)
        except Exception as exc:
            log.warning("social.background_refresh_failed", platform=platform, error=str(exc))
        finally:
            self._refreshing.difference_update(wanted)

    def stale_ids(self, posts: list[Any]) -> list[str]:
        return [p.id for p in posts if self.is_stale(p)][:LIST_REFRESH_BATCH]

    async def list_drafts(
        self, db: AsyncSession, site_id: str, state: str | None, paging: PaginationParams
    ) -> PaginatedApiResponse[SocialDraft]:
        return await drafts.page(db, site_id, state, paging)

    async def get_draft(self, db: AsyncSession, site_id: str, draft_id: str) -> SocialDraft:
        draft = await drafts.get(db, site_id, draft_id)
        if draft is None:
            raise HTTPException(404, DRAFT_NOT_FOUND)
        return draft

    async def create_draft(
        self, db: AsyncSession, user_id: str, site_id: str, body: SocialDraftCreate
    ) -> SocialDraft:
        values = body.model_dump()
        values["subreddit"] = _subreddit(body.subreddit)
        values["title"] = (body.title or "").strip() or None
        values["links"] = links_in(body.text)
        draft = await drafts.create(db, user_id, site_id, values)
        log.info("social.draft_saved", site_id=site_id, draft_id=draft.id, by=body.created_by)
        return draft

    async def update_draft(
        self, db: AsyncSession, site_id: str, draft_id: str, body: SocialDraftUpdate
    ) -> SocialDraft:
        draft = await self.get_draft(db, site_id, draft_id)
        if draft.state == "posted":
            raise HTTPException(409, DRAFT_DONE)
        values = body.model_dump(exclude_unset=True)
        if "subreddit" in values:
            values["subreddit"] = _subreddit(values["subreddit"])
        if "title" in values:
            values["title"] = (values["title"] or "").strip() or None
        if values.get("text") is not None:
            values["links"] = links_in(values["text"])
        if not values:
            return draft
        return await drafts.update(db, draft_id, values)

    async def delete_draft(self, db: AsyncSession, site_id: str, draft_id: str) -> None:
        await self.get_draft(db, site_id, draft_id)
        await drafts.delete(db, draft_id)

    async def post_draft(
        self, db: AsyncSession, user_id: str, site_id: str, draft_id: str, body: SocialDraftPost
    ) -> SocialDraft:
        draft = await self.get_draft(db, site_id, draft_id)
        if draft.state != "draft":
            raise HTTPException(409, DRAFT_DONE)
        limit = NETWORK_LIMIT.get(draft.network)
        if limit is not None and len(draft.text) > limit:
            raise ValueError(
                f"The post is longer than {NETWORK_NAME[draft.network]} allows ({limit} characters)."
            )
        post: AnyPost
        if draft.network == "twitter":
            post = await self.publish_twitter(
                db,
                user_id,
                site_id,
                TwitterPostCreate(text=draft.text, connection_id=body.connection_id),
            )
        elif draft.network == "linkedin":
            post = await self.publish_linkedin(
                db,
                user_id,
                site_id,
                LinkedinPostCreate(
                    text=draft.text, visibility=body.visibility, connection_id=body.connection_id
                ),
            )
        else:
            if not draft.subreddit or not draft.title:
                raise ValueError("A Reddit post needs a subreddit and a title.")
            post = await self.publish_reddit(
                db,
                user_id,
                site_id,
                RedditPostCreate(
                    subreddit=draft.subreddit,
                    title=draft.title,
                    text=draft.text,
                    connection_id=body.connection_id,
                ),
            )
        updated = await drafts.update(db, draft_id, {"state": "posted", "post_url": post.url})
        await db.commit()
        return updated

    async def _failed(
        self, db: AsyncSession, platform: Platform, post_id: str, error: str
    ) -> AnyPost:
        log.info("social.metrics_failed", platform=platform, post_id=post_id, error=error)
        updated = await _repo(platform).update(
            db, post_id, {"metrics_refreshed_at": datetime.now(UTC), "metrics_error": error}
        )
        await db.commit()
        return updated

    def _tally(self, error: str | None, refreshed: int, failed: int) -> tuple[int, int]:
        return (refreshed, failed + 1) if error else (refreshed + 1, failed)


social_service = SocialService()
