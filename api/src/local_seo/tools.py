from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.local_seo.schemas import (
    KeywordUpsertItem,
    ReplyDraftItem,
    ScanStartResponse,
    UpsertResponse,
)
from src.local_seo.service import local_seo_service


@tool(writes=True, desk="local-seo")
async def local_save_keywords(
    location_id: str, keywords: list[KeywordUpsertItem]
) -> UpsertResponse:
    """Add or update searches tracked for a location, upserted by text, each with importance
    (low, medium, high) and the reason. After probing one with maps_rank_at, pass probed true
    and probe_rank (null when the business is not in the top 20)."""
    if not keywords:
        raise ValueError("keywords must not be empty.")
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.upsert_keywords(
            db, ctx.user_id, ctx.site_id, location_id, keywords
        )


@tool(writes=True, desk="local-seo")
async def local_remove_keywords(keyword_ids: list[str]) -> list[str]:
    """Stop tracking searches by id. Only when the user asks."""
    if not keyword_ids:
        raise ValueError("keyword_ids must not be empty.")
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.delete_keywords(db, ctx.site_id, keyword_ids)


@tool(writes=True, desk="local-seo")
async def local_start_scan(
    location_id: str, keyword: str, skip_cache: bool = False
) -> ScanStartResponse:
    """Start a grid scan of ONE keyword at one location and return at once; it runs in the
    background for about 5 minutes and costs credits. Scan only keywords the user asked for or
    agreed to; skip_cache only when they ask for fresh results. Read local_scan for progress."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.start_scan(
            db, ctx.user_id, ctx.site_id, location_id, None, keyword, skip_cache, "agent"
        )


@tool(writes=True, desk="local-seo")
async def local_save_reply_drafts(drafts: list[ReplyDraftItem]) -> list[str]:
    """Save reply drafts to reviews by review id. The user edits and posts each reply in Google
    themselves; nothing is posted."""
    if not drafts:
        raise ValueError("drafts must not be empty.")
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.save_reply_drafts(db, ctx.site_id, drafts)
