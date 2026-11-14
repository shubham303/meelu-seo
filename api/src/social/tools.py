from typing import Literal

from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.social.schemas import (
    LinkedinPost,
    LinkedinPostCreate,
    MetricsRefreshed,
    Platform,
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
    connection_id: str | None = None,
) -> TwitterPost | LinkedinPost:
    """Publish a text post on the user's own X (twitter) or LinkedIn account and record it for
    tracking. Only the exact text the user approved; no images. visibility applies to LinkedIn;
    connection_id only when the account has several connections."""
    ctx = require_site()
    async with unit_of_work() as db:
        if platform == "twitter":
            return await social_service.publish_twitter(
                db,
                ctx.user_id,
                ctx.site_id,
                TwitterPostCreate(text=text, connection_id=connection_id),
            )
        return await social_service.publish_linkedin(
            db,
            ctx.user_id,
            ctx.site_id,
            LinkedinPostCreate(text=text, visibility=visibility, connection_id=connection_id),
        )


@tool(desk=DESK)
async def refresh_social_metrics(platform: Platform) -> MetricsRefreshed:
    """Fetch the latest engagement numbers of this website's recorded posts on one platform
    whose numbers are older than 15 minutes, at most 50 per call. Call it before judging
    engagement."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await social_service.refresh_stale(db, ctx.user_id, ctx.site_id, platform)
