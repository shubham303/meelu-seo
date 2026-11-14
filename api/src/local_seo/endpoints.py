from collections.abc import Awaitable
from datetime import UTC, date, datetime, timedelta
from typing import TypeVar

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.connected_apps.catalog import LOCAL_SEO
from src.connected_apps.composio import ComposioNotConfiguredError
from src.connected_apps.schemas import AppConnections
from src.connected_apps.service import connected_app_service
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.local_seo.schemas import (
    AvailableLocation,
    Category,
    Deleted,
    Location,
    LocationAdd,
    LocationUpdate,
    MetricsDay,
    Post,
    PostCreate,
    ProfileChange,
    ProfileUpdate,
    QrFormat,
    Review,
    ReviewDraft,
    ReviewFilters,
    ReviewReply,
    SearchTerm,
    Suggestion,
    SuggestionArea,
    SuggestionCreate,
    SuggestionFilters,
    SuggestionKind,
    SuggestionState,
    SuggestionUpdate,
    SyncResult,
)
from src.local_seo.service import local_seo_service
from src.providers.errors import ProviderRequestError

router = APIRouter(prefix="/local-seo")

T = TypeVar("T")
DEFAULT_METRIC_DAYS = 90
QR_MEDIA = {"svg": "image/svg+xml", "png": "image/png"}


async def _guarded(work: Awaitable[T]) -> T:
    try:
        return await work
    except ComposioNotConfiguredError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (ValueError, ProviderRequestError) as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/accounts")
async def list_accounts(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[AppConnections]:
    apps = await _guarded(connected_app_service.overview(db, ctx.user_id, ctx.site_id))
    return [a for a in apps if a.desk == LOCAL_SEO.name]


@router.get("/available-locations")
async def list_available_locations(
    connection_id: str | None = Query(None, alias="connectionId"),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[AvailableLocation]:
    return await _guarded(local_seo_service.available(db, ctx.user_id, ctx.site_id, connection_id))


@router.get("/locations")
async def list_locations(
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[Location]:
    found = await local_seo_service.list_locations(db, ctx.site_id)
    for location in found:
        if local_seo_service.is_stale(location):
            background.add_task(
                local_seo_service.sync_in_background, ctx.user_id, ctx.site_id, location.id
            )
    return found


@router.post("/locations", status_code=201)
async def add_location(
    body: LocationAdd,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Location:
    location = await _guarded(local_seo_service.add(db, ctx.user_id, ctx.site_id, body))
    background.add_task(local_seo_service.sync_in_background, ctx.user_id, ctx.site_id, location.id)
    return location


@router.get("/locations/{location_id}")
async def get_location(
    location_id: str,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Location:
    location = await local_seo_service.get(db, ctx.site_id, location_id)
    if local_seo_service.is_stale(location):
        background.add_task(
            local_seo_service.sync_in_background, ctx.user_id, ctx.site_id, location.id
        )
    return location


@router.patch("/locations/{location_id}")
async def update_location(
    location_id: str,
    body: LocationUpdate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Location:
    return await local_seo_service.update_location(db, ctx.site_id, location_id, body)


@router.delete("/locations/{location_id}")
async def remove_location(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Deleted:
    return await local_seo_service.remove(db, ctx.site_id, location_id)


@router.post("/locations/{location_id}/sync")
async def sync_location(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SyncResult:
    return await _guarded(local_seo_service.sync(db, ctx.user_id, ctx.site_id, location_id))


@router.patch("/locations/{location_id}/profile")
async def update_profile(
    location_id: str,
    body: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Location:
    return await _guarded(
        local_seo_service.update_profile(db, ctx.user_id, ctx.site_id, location_id, body)
    )


@router.get("/locations/{location_id}/review-qr")
async def review_qr(
    location_id: str,
    format: QrFormat = Query("svg"),
    download: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    body = await local_seo_service.review_qr(db, ctx.site_id, location_id, format)
    headers = (
        {"Content-Disposition": f'attachment; filename="review-qr.{format}"'} if download else {}
    )
    return Response(content=body, media_type=QR_MEDIA[format], headers=headers)


@router.get("/locations/{location_id}/changes")
async def list_profile_changes(
    location_id: str,
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[ProfileChange]:
    return await local_seo_service.profile_changes(db, ctx.site_id, location_id, paging)


@router.get("/locations/{location_id}/categories")
async def search_categories(
    location_id: str,
    query: str = Query(..., min_length=2),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[Category]:
    return await _guarded(
        local_seo_service.categories(db, ctx.user_id, ctx.site_id, location_id, query)
    )


@router.get("/locations/{location_id}/metrics")
async def list_metrics(
    location_id: str,
    start: date | None = Query(None),
    end: date | None = Query(None),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[MetricsDay]:
    last = end or datetime.now(UTC).date()
    first = start or last - timedelta(days=DEFAULT_METRIC_DAYS)
    return await local_seo_service.metrics(db, ctx.site_id, location_id, first, last)


@router.get("/locations/{location_id}/search-terms")
async def list_search_terms(
    location_id: str,
    month: date | None = Query(None),
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[SearchTerm]:
    return await local_seo_service.search_terms(db, ctx.site_id, location_id, month, paging)


@router.get("/reviews")
async def list_reviews(
    location_id: str | None = Query(None, alias="locationId"),
    rating: int | None = Query(None, ge=1, le=5),
    replied: bool | None = Query(None),
    has_draft: bool | None = Query(None, alias="hasDraft"),
    search: str | None = Query(None),
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[Review]:
    filters = ReviewFilters(
        location_id=location_id, rating=rating, replied=replied, has_draft=has_draft, search=search
    )
    return await local_seo_service.list_reviews(db, ctx.site_id, filters, paging)


@router.get("/reviews/{review_id}")
async def get_review(
    review_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Review:
    return await local_seo_service.get_review(db, ctx.site_id, review_id)


@router.patch("/reviews/{review_id}")
async def save_review_draft(
    review_id: str,
    body: ReviewDraft,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Review:
    return await local_seo_service.save_draft(db, ctx.site_id, review_id, body.reply_draft)


@router.put("/reviews/{review_id}/reply")
async def reply_to_review(
    review_id: str,
    body: ReviewReply,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Review:
    return await _guarded(
        local_seo_service.reply(db, ctx.user_id, ctx.site_id, review_id, body.text)
    )


@router.delete("/reviews/{review_id}/reply")
async def delete_review_reply(
    review_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Review:
    return await _guarded(local_seo_service.delete_reply(db, ctx.user_id, ctx.site_id, review_id))


@router.get("/posts")
async def list_posts(
    location_id: str | None = Query(None, alias="locationId"),
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[Post]:
    return await local_seo_service.list_posts(db, ctx.site_id, location_id, paging)


@router.post("/locations/{location_id}/posts", status_code=201)
async def publish_post(
    location_id: str,
    body: PostCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Post:
    return await _guarded(
        local_seo_service.publish_post(db, ctx.user_id, ctx.site_id, location_id, body)
    )


@router.get("/posts/{post_id}")
async def get_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Post:
    return await local_seo_service.get_post(db, ctx.site_id, post_id)


@router.delete("/posts/{post_id}")
async def delete_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Deleted:
    return await _guarded(local_seo_service.delete_post(db, ctx.user_id, ctx.site_id, post_id))


@router.get("/suggestions")
async def list_suggestions(
    state: SuggestionState | None = Query(None),
    kind: SuggestionKind | None = Query(None),
    area: SuggestionArea | None = Query(None),
    location_id: str | None = Query(None, alias="locationId"),
    search: str | None = Query(None),
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[Suggestion]:
    filters = SuggestionFilters(
        state=state, kind=kind, area=area, location_id=location_id, search=search
    )
    return await local_seo_service.list_suggestions(db, ctx.site_id, filters, paging)


@router.post("/suggestions", status_code=201)
async def create_suggestion(
    body: SuggestionCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Suggestion:
    return await local_seo_service.create_suggestion(db, ctx.user_id, ctx.site_id, body)


@router.get("/suggestions/{suggestion_id}")
async def get_suggestion(
    suggestion_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Suggestion:
    return await local_seo_service.get_suggestion(db, ctx.site_id, suggestion_id)


@router.patch("/suggestions/{suggestion_id}")
async def update_suggestion(
    suggestion_id: str,
    body: SuggestionUpdate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Suggestion:
    return await local_seo_service.update_suggestion(db, ctx.site_id, suggestion_id, body)


@router.delete("/suggestions/{suggestion_id}")
async def delete_suggestion(
    suggestion_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Deleted:
    return await local_seo_service.delete_suggestion(db, ctx.site_id, suggestion_id)
