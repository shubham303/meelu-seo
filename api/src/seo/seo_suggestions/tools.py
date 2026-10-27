from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.seo.seo_suggestions.constants import SuggestionPriority, SuggestionState
from src.seo.seo_suggestions.schemas import (
    SuggestionCreateRequest,
    SuggestionDeleted,
    SuggestionRecord,
    SuggestionUpdateRequest,
)
from src.seo.seo_suggestions.service import seo_suggestion_service

DESK = "seo"


@tool(writes=True, desk=DESK)
async def save_seo_suggestion(
    title: str,
    suggestion: str,
    evidence: str,
    priority: SuggestionPriority = "p2",
    urls: list[str] | None = None,
    keyword: str | None = None,
    report_id: str | None = None,
) -> SuggestionRecord:
    """Save one SEO suggestion for the user to approve or reject: what to do and why in
    `suggestion`, the data it rests on in `evidence`, the pages involved in `urls`. Pass
    `report_id` when a saved report holds the analysis. Priority p0 (most urgent) to p3."""
    ctx = require_site()
    body = SuggestionCreateRequest(
        title=title,
        suggestion=suggestion,
        evidence=evidence,
        priority=priority,
        urls=urls or [],
        keyword=keyword,
        report_id=report_id,
    )
    async with unit_of_work() as db:
        return await seo_suggestion_service.create(db, ctx.user_id, ctx.site_id, body)


@tool(writes=True, desk=DESK)
async def update_seo_suggestion(
    suggestion_id: str,
    title: str | None = None,
    suggestion: str | None = None,
    evidence: str | None = None,
    priority: SuggestionPriority | None = None,
    urls: list[str] | None = None,
    keyword: str | None = None,
    report_id: str | None = None,
    state: SuggestionState | None = None,
    rejection_reason: str | None = None,
) -> SuggestionRecord:
    """Change a saved SEO suggestion by id; only the fields passed change, and an empty
    string clears keyword, report_id or rejection_reason. Set `state` (approved, rejected
    with a reason, done, open) only when the user says so."""
    ctx = require_site()
    passed = {
        key: value
        for key, value in {
            "title": title,
            "suggestion": suggestion,
            "evidence": evidence,
            "priority": priority,
            "urls": urls,
            "keyword": keyword,
            "report_id": report_id,
            "state": state,
            "rejection_reason": rejection_reason,
        }.items()
        if value is not None
    }
    body = SuggestionUpdateRequest(**passed)
    async with unit_of_work() as db:
        return await seo_suggestion_service.update(
            db, ctx.user_id, ctx.site_id, suggestion_id, body
        )


@tool(writes=True, desk=DESK)
async def delete_seo_suggestion(suggestion_id: str) -> SuggestionDeleted:
    """Delete a saved SEO suggestion by id. Only when the user asks."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await seo_suggestion_service.delete(db, ctx.site_id, suggestion_id)
