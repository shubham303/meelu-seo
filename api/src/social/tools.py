from typing import Literal

from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.social.schemas import (
    LinkedinPost,
    LinkedinPostCreate,
    MetricsRefreshed,
    Platform,
    RedditPost,
    RedditPostCreate,
    SocialDraft,
    SocialDraftCreate,
    TwitterPost,
    TwitterPostCreate,
)
from src.social.service import social_service

DESK = "social"


@tool(writes=True, desk=DESK)
async def publish_social_post(
    platform: Platform,
    text: str,
    visibility: Literal["PUBLIC", "CONNECTIONS"] = "PUBLIC",
    subreddit: str | None = None,
    title: str | None = None,
    connection_id: str | None = None,
) -> TwitterPost | LinkedinPost | RedditPost:
    """Publish a post on the user's own X (twitter), LinkedIn or Reddit account and record it for
    tracking. Only the exact text the user approved; no images. visibility applies to LinkedIn;
    Reddit needs the subreddit and title; connection_id only when the account has several."""
    ctx = require_site()
    async with unit_of_work() as db:
        if platform == "twitter":
            return await social_service.publish_twitter(
                db,
                ctx.user_id,
                ctx.site_id,
                TwitterPostCreate(text=text, connection_id=connection_id),
            )
        if platform == "linkedin":
            return await social_service.publish_linkedin(
                db,
                ctx.user_id,
                ctx.site_id,
                LinkedinPostCreate(text=text, visibility=visibility, connection_id=connection_id),
            )
        if not subreddit or not title:
            raise ValueError("A Reddit post needs a subreddit and a title.")
        return await social_service.publish_reddit(
            db,
            ctx.user_id,
            ctx.site_id,
            RedditPostCreate(
                subreddit=subreddit, title=title, text=text, connection_id=connection_id
            ),
        )


@tool(writes=True, desk=DESK)
async def save_social_draft(
    platform: Platform,
    text: str,
    reason: str | None = None,
    subreddit: str | None = None,
    title: str | None = None,
) -> SocialDraft:
    """Save a post as a draft on the Social screen, where the user edits it and posts it
    themselves. reason says in one sentence why this post is worth making. Reddit drafts need
    the subreddit and title."""
    ctx = require_site()
    async with unit_of_work() as db:
        draft = await social_service.create_draft(
            db,
            ctx.user_id,
            ctx.site_id,
            SocialDraftCreate(
                network=platform,
                text=text,
                reason=reason,
                subreddit=subreddit,
                title=title,
                created_by="meelu",
            ),
        )
        await db.commit()
        return draft


@tool(desk=DESK)
async def refresh_social_metrics(platform: Platform) -> MetricsRefreshed:
    """Fetch the latest engagement numbers of this website's recorded posts on one platform
    whose numbers are older than 15 minutes, at most 50 per call. Call it before judging
    engagement."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await social_service.refresh_stale(db, ctx.user_id, ctx.site_id, platform)
