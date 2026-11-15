from typing import Annotated, Any

from pydantic import Field

from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.core.schemas import TITLE_HINT
from src.local_seo.schemas import (
    ActionType,
    AvailableLocation,
    Category,
    Deleted,
    DraftItem,
    Location,
    LocationAdd,
    Post,
    PostCreate,
    ProfileUpdate,
    Review,
    Suggestion,
    SuggestionArea,
    SuggestionCreate,
    SuggestionFact,
    SuggestionKind,
    SuggestionPriority,
    SuggestionState,
    SuggestionUpdate,
    SyncResult,
)
from src.local_seo.service import local_seo_service

DESK = "local-seo"

TITLE = Annotated[str, Field(description=f"{TITLE_HINT}; put details in suggestion and evidence")]

OPTIONAL_TITLE = Annotated[
    str | None, Field(description=f"{TITLE_HINT}; put details in suggestion and evidence")
]


@tool(desk=DESK)
async def list_google_business_locations() -> list[AvailableLocation]:
    """The Google Business Profile locations the connected Google account manages, with the
    Meelu location id of the ones already added to this website."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.available(db, ctx.user_id, ctx.site_id, None)


@tool(writes=True, desk=DESK)
async def add_business_location(account_name: str, location_name: str) -> Location:
    """Add one Google Business Profile location to this website and read its profile. Only the
    location the user picked."""
    ctx = require_site()
    body = LocationAdd(account_name=account_name, location_name=location_name)
    async with unit_of_work() as db:
        location = await local_seo_service.add(db, ctx.user_id, ctx.site_id, body)
        await local_seo_service.sync(db, ctx.user_id, ctx.site_id, location.id)
        return await local_seo_service.get(db, ctx.site_id, location.id)


@tool(desk=DESK)
async def sync_business_profile(location_id: str) -> SyncResult:
    """Read the location's profile, new reviews, daily performance and monthly search terms
    from Google into the local tables. Call it before judging anything that may be stale."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.sync(db, ctx.user_id, ctx.site_id, location_id)


@tool(desk=DESK)
async def search_business_categories(location_id: str, query: str) -> list[Category]:
    """Google Business Profile categories whose name starts with the query, with the
    categories/gcid id a profile update needs."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.categories(db, ctx.user_id, ctx.site_id, location_id, query)


@tool(writes=True, desk=DESK)
async def update_business_profile(
    location_id: str,
    title: str | None = None,
    phone: str | None = None,
    additional_phones: list[str] | None = None,
    website_uri: str | None = None,
    description: str | None = None,
    address: dict[str, Any] | None = None,
    regular_hours: dict[str, Any] | None = None,
    special_hours: dict[str, Any] | None = None,
    service_area: dict[str, Any] | None = None,
    primary_category_id: str | None = None,
    additional_category_ids: list[str] | None = None,
    services: list[dict[str, Any]] | None = None,
) -> Location:
    """Change the public Google Business Profile: only the fields passed, exactly as the user
    approved. address, hours, service_area and services take Google's own JSON shape, as
    stored in local_locations; categories take categories/gcid ids."""
    ctx = require_site()
    passed = {
        k: v
        for k, v in {
            "title": title,
            "phone": phone,
            "additional_phones": additional_phones,
            "website_uri": website_uri,
            "description": description,
            "address": address,
            "regular_hours": regular_hours,
            "special_hours": special_hours,
            "service_area": service_area,
            "primary_category_id": primary_category_id,
            "additional_category_ids": additional_category_ids,
            "services": services,
        }.items()
        if v is not None
    }
    body = ProfileUpdate(**passed)
    async with unit_of_work() as db:
        return await local_seo_service.update_profile(
            db, ctx.user_id, ctx.site_id, location_id, body
        )


@tool(writes=True, desk=DESK)
async def save_review_reply_drafts(drafts: list[DraftItem]) -> list[Review]:
    """Save draft replies on reviews for the user to edit and post from the Local SEO desk.
    Nothing reaches Google."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.save_drafts(db, ctx.site_id, drafts)


@tool(writes=True, desk=DESK)
async def reply_to_review(review_id: str, text: str) -> Review:
    """Publish a public reply to a Google review, replacing any earlier reply. Only the exact
    text the user approved."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.reply(db, ctx.user_id, ctx.site_id, review_id, text)


@tool(writes=True, desk=DESK)
async def publish_business_post(
    location_id: str,
    summary: str,
    action_type: ActionType | None = None,
    action_url: str | None = None,
) -> Post:
    """Publish a text update on the Google Business Profile, with an optional button. Only the
    exact text the user approved; CALL needs no link, every other button does."""
    ctx = require_site()
    body = PostCreate(summary=summary, action_type=action_type, action_url=action_url)
    async with unit_of_work() as db:
        return await local_seo_service.publish_post(db, ctx.user_id, ctx.site_id, location_id, body)


@tool(writes=True, desk=DESK)
async def save_local_suggestion(
    kind: SuggestionKind,
    area: SuggestionArea,
    title: TITLE,
    suggestion: str,
    evidence: str,
    facts: list[SuggestionFact] | None = None,
    location_id: str | None = None,
    priority: SuggestionPriority = "p2",
    urls: list[str] | None = None,
    keyword: str | None = None,
) -> Suggestion:
    """Save one Local SEO suggestion for the user to approve or discard: what to change and why
    in plain words in `suggestion`, the data it rests on in `evidence`, two to four key numbers
    in `facts`, the pages in `urls`. Refused when the same kind, keyword or title and pages
    already exist in any state."""
    ctx = require_site()
    body = SuggestionCreate(
        kind=kind,
        area=area,
        title=title,
        suggestion=suggestion,
        evidence=evidence,
        facts=facts or [],
        location_id=location_id,
        priority=priority,
        urls=urls or [],
        keyword=keyword,
    )
    async with unit_of_work() as db:
        return await local_seo_service.create_suggestion(db, ctx.user_id, ctx.site_id, body)


@tool(writes=True, desk=DESK)
async def update_local_suggestion(
    suggestion_id: str,
    kind: SuggestionKind | None = None,
    area: SuggestionArea | None = None,
    title: OPTIONAL_TITLE = None,
    suggestion: str | None = None,
    evidence: str | None = None,
    facts: list[SuggestionFact] | None = None,
    priority: SuggestionPriority | None = None,
    urls: list[str] | None = None,
    keyword: str | None = None,
    state: SuggestionState | None = None,
    rejection_reason: str | None = None,
) -> Suggestion:
    """Change a saved Local SEO suggestion; only the fields passed change. Set `state` only
    when the user says so."""
    ctx = require_site()
    passed = {
        k: v
        for k, v in {
            "kind": kind,
            "area": area,
            "title": title,
            "suggestion": suggestion,
            "evidence": evidence,
            "facts": facts,
            "priority": priority,
            "urls": urls,
            "keyword": keyword,
            "state": state,
            "rejection_reason": rejection_reason,
        }.items()
        if v is not None
    }
    async with unit_of_work() as db:
        return await local_seo_service.update_suggestion(
            db, ctx.site_id, suggestion_id, SuggestionUpdate(**passed)
        )


@tool(writes=True, desk=DESK)
async def delete_local_suggestion(suggestion_id: str) -> Deleted:
    """Delete a saved Local SEO suggestion. Only when the user asks."""
    ctx = require_site()
    async with unit_of_work() as db:
        return await local_seo_service.delete_suggestion(db, ctx.site_id, suggestion_id)
