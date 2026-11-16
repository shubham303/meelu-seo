from typing import Annotated

from pydantic import Field

from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.core.schemas import TITLE_HINT
from src.seo.seo_suggestions.constants import SuggestionKind, SuggestionPriority, SuggestionState
from src.seo.seo_suggestions.schemas import (
    SuggestionCreateRequest,
    SuggestionDeleted,
    SuggestionFact,
    SuggestionRecord,
    SuggestionUpdateRequest,
)
from src.seo.seo_suggestions.service import seo_suggestion_service

DESK = "seo"

TITLE = Annotated[str, Field(description=f"{TITLE_HINT}; put details in suggestion and evidence")]

OPTIONAL_TITLE = Annotated[
    str | None, Field(description=f"{TITLE_HINT}; put details in suggestion and evidence")
]


@tool(writes=True, desk=DESK)
async def save_seo_suggestion(
    kind: SuggestionKind,
    title: TITLE,
    suggestion: str,
    evidence: str,
    facts: list[SuggestionFact] | None = None,
    priority: SuggestionPriority = "p2",
    urls: list[str] | None = None,
    keyword: str | None = None,
) -> SuggestionRecord:
    """Save one SEO suggestion for the user to approve or discard: what to do and why in plain
    words in `suggestion`, the data it rests on in `evidence`, two to four key numbers in
    `facts`, the pages in `urls`. Refused when the same kind, keyword or title and pages
    already exist in any state. Priority p0 (most urgent) to p3."""
    ctx = require_site()
    body = SuggestionCreateRequest(
        kind=kind,
        title=title,
        suggestion=suggestion,
        evidence=evidence,
        facts=facts or [],
        priority=priority,
        urls=urls or [],
        keyword=keyword,
    )
    async with unit_of_work() as db:
        return await seo_suggestion_service.create(db, ctx.user_id, ctx.site_id, body)


@tool(writes=True, desk=DESK)
async def update_seo_suggestion(
    suggestion_id: str,
    kind: SuggestionKind | None = None,
    title: OPTIONAL_TITLE = None,
    suggestion: str | None = None,
    evidence: str | None = None,
    facts: list[SuggestionFact] | None = None,
    priority: SuggestionPriority | None = None,
    urls: list[str] | None = None,
    keyword: str | None = None,
    state: SuggestionState | None = None,
    rejection_reason: str | None = None,
    ticket_url: str | None = None,
) -> SuggestionRecord:
    """Change a saved SEO suggestion by id; only the fields passed change, and an empty
    string clears keyword, rejection_reason or ticket_url. Set `state` (approved, rejected with
    a reason, done, open) only when the user says so; set `ticket_url` right after you create
    the ticket the user approved."""
    ctx = require_site()
    passed = {
        key: value
        for key, value in {
            "kind": kind,
            "title": title,
            "suggestion": suggestion,
            "evidence": evidence,
            "facts": facts,
            "priority": priority,
            "urls": urls,
            "keyword": keyword,
            "state": state,
            "rejection_reason": rejection_reason,
            "ticket_url": ticket_url,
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
