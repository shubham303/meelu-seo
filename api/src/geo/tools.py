from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.geo.schemas import (
    ChecksStartResponse,
    QueryPatchRequest,
    QuerySuggestItem,
    QueryUpsertItem,
    SuggestResponse,
    UpsertResponse,
)
from src.geo.service import geo_service


@tool(writes=True, desk="geo")
async def geo_save_queries(queries: list[QueryUpsertItem]) -> UpsertResponse:
    """Add or update tracked questions, upserted by text: [{text, enabled?, source?}].
    Use source "suggested" for ones you propose."""
    if not queries:
        raise ValueError("queries must not be empty.")
    ctx = require_site()
    async with unit_of_work() as db:
        return await geo_service.upsert_queries(db, ctx.user_id, ctx.site_id, queries)


@tool(writes=True, desk="geo")
async def geo_remove_queries(query_ids: list[str]) -> list[str]:
    """Stop tracking questions by id, deleting their checks. Only when the user asks."""
    if not query_ids:
        raise ValueError("query_ids must not be empty.")
    ctx = require_site()
    async with unit_of_work() as db:
        return await geo_service.delete_queries(db, ctx.site_id, query_ids)


@tool(writes=True, desk="geo")
async def geo_check_queries(query_ids: list[str] | None = None) -> ChecksStartResponse:
    """Start a check for each question id (none = every question not checked in 7 days).
    Costs paid AI answers and model calls; results land in geo_check within minutes."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await geo_service.start_checks(db, ctx.user_id, ctx.site_id, query_ids)


@tool(writes=True, desk="geo")
async def geo_set_question_page(query_id: str, page_id: str | None = None) -> ChecksStartResponse:
    """Set the page every check of a question judges (page_id null clears it), then re-check it.
    The re-check reuses the last check's AI answers when under a week old. Only when the user asks."""
    ctx = require_site()
    async with unit_of_work() as db:
        await geo_service.patch_query(db, ctx.site_id, query_id, QueryPatchRequest(page_id=page_id))
        return await geo_service.start_checks(
            db, ctx.user_id, ctx.site_id, [query_id], reuse_answers=True
        )


@tool(writes=True, desk="geo")
async def suggest_geo_queries(questions: list[QuerySuggestItem]) -> SuggestResponse:
    """Suggest up to 10 questions to track, each with a one-sentence reason. They wait for the
    user's approval; any question already tracked, suggested or discarded is skipped."""
    if not questions:
        raise ValueError("questions must not be empty.")
    ctx = require_site()
    async with unit_of_work() as db:
        return await geo_service.suggest_queries(db, ctx.user_id, ctx.site_id, questions)
