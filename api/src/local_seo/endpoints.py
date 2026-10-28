from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.local_seo.schemas import (
    CompetitorResponse,
    DeleteResponse,
    IssuePatchRequest,
    IssueResponse,
    KeywordPatchRequest,
    KeywordResponse,
    KeywordUpsertItem,
    KeywordWithScanResponse,
    LocationPatchRequest,
    LocationResponse,
    LocationsSyncRequest,
    LocationsSyncResponse,
    MetricDayResponse,
    MetricsSyncRequest,
    ProfileChangeResponse,
    ReviewPatchRequest,
    ReviewResponse,
    ReviewsSyncRequest,
    ScanDetailResponse,
    ScanResponse,
    ScanStartRequest,
    ScanStartResponse,
    SearchTermResponse,
    SearchTermsSyncRequest,
    SummaryResponse,
    SyncStateLocation,
    UpsertResponse,
)
from src.local_seo.service import local_seo_service
from src.settings import settings


async def require_local_seo() -> None:
    if not settings.local_seo_enabled:
        raise HTTPException(404, "Local SEO is not available yet.")


router = APIRouter(dependencies=[Depends(require_local_seo)])


@router.get("/local/locations")
async def list_locations(
    db: AsyncSession = Depends(get_db), ctx: AuthContext = Depends(require_site)
) -> list[LocationResponse]:
    return await local_seo_service.list_locations(db, ctx.site_id)


@router.get("/local/locations/{location_id}")
async def get_location(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LocationResponse:
    return await local_seo_service.get_location(db, ctx.site_id, location_id)


@router.patch("/local/locations/{location_id}")
async def patch_location(
    location_id: str,
    body: LocationPatchRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LocationResponse:
    return await local_seo_service.patch_location(db, ctx.user_id, ctx.site_id, location_id, body)


@router.delete("/local/locations/{location_id}")
async def delete_location(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> DeleteResponse:
    return DeleteResponse(id=await local_seo_service.delete_location(db, ctx.site_id, location_id))


@router.get("/local/locations/{location_id}/summary")
async def get_summary(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SummaryResponse:
    return await local_seo_service.summary(db, ctx.site_id, location_id)


@router.get("/local/locations/{location_id}/keywords")
async def list_keywords(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[KeywordWithScanResponse]:
    return await local_seo_service.list_keywords(db, ctx.site_id, location_id)


@router.post("/local/locations/{location_id}/keywords")
async def upsert_keywords(
    location_id: str,
    body: list[KeywordUpsertItem],
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> UpsertResponse:
    return await local_seo_service.upsert_keywords(db, ctx.user_id, ctx.site_id, location_id, body)


@router.patch("/local/keywords/{keyword_id}")
async def patch_keyword(
    keyword_id: str,
    body: KeywordPatchRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> KeywordResponse:
    return await local_seo_service.patch_keyword(db, ctx.site_id, keyword_id, body)


@router.delete("/local/keywords/{keyword_id}")
async def delete_keyword(
    keyword_id: str,
    response: Response,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> DeleteResponse:
    deleted = await local_seo_service.delete_keywords(db, ctx.site_id, [keyword_id])
    if not deleted:
        response.status_code = 404
    return DeleteResponse(id=keyword_id)


@router.get("/local/scans")
async def list_scans(
    location_id: str | None = Query(None, alias="locationId"),
    keyword_id: str | None = Query(None, alias="keywordId"),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ScanResponse]:
    return await local_seo_service.list_scans(db, ctx.site_id, location_id, keyword_id, paging)


@router.post("/local/scans")
async def start_scan(
    body: ScanStartRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> ScanStartResponse:
    response.status_code = 202
    return await local_seo_service.start_scan(
        db,
        ctx.user_id,
        ctx.site_id,
        body.location_id,
        body.keyword_id,
        body.keyword,
        body.skip_cache,
        "user",
    )


@router.get("/local/scans/{scan_id}")
async def get_scan(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> ScanDetailResponse:
    return await local_seo_service.get_scan(db, ctx.site_id, scan_id)


@router.post("/local/scans/{scan_id}/stop")
async def stop_scan(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> ScanResponse:
    return await local_seo_service.stop_scan(db, ctx.site_id, scan_id)


@router.delete("/local/scans/{scan_id}")
async def delete_scan(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> DeleteResponse:
    return DeleteResponse(id=await local_seo_service.delete_scan(db, ctx.site_id, scan_id))


@router.get("/local/locations/{location_id}/competitors")
async def list_competitors(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[CompetitorResponse]:
    return await local_seo_service.competitors(db, ctx.site_id, location_id)


@router.get("/local/locations/{location_id}/issues")
async def list_issues(
    location_id: str,
    state: str | None = None,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[IssueResponse]:
    return await local_seo_service.list_issues(db, ctx.site_id, location_id, state)


@router.patch("/local/issues/{issue_id}")
async def patch_issue(
    issue_id: str,
    body: IssuePatchRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> IssueResponse:
    return await local_seo_service.patch_issue(db, ctx.site_id, issue_id, body.state)


@router.get("/local/locations/{location_id}/changes")
async def list_changes(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ProfileChangeResponse]:
    return await local_seo_service.list_changes(db, ctx.site_id, location_id, paging)


@router.post("/local/locations/{location_id}/changes/seen")
async def mark_changes_seen(
    location_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> UpsertResponse:
    count = await local_seo_service.mark_changes_seen(db, ctx.site_id, location_id)
    return UpsertResponse(inserted=0, updated=count)


@router.get("/local/locations/{location_id}/metrics")
async def list_metrics(
    location_id: str,
    days: int = 90,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[MetricDayResponse]:
    return await local_seo_service.list_metrics(db, ctx.site_id, location_id, days)


@router.get("/local/locations/{location_id}/search-terms")
async def list_search_terms(
    location_id: str,
    month: date | None = None,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[SearchTermResponse]:
    return await local_seo_service.list_search_terms(db, ctx.site_id, location_id, month, paging)


@router.get("/local/locations/{location_id}/reviews")
async def list_reviews(
    location_id: str,
    unanswered: bool | None = None,
    max_rating: int | None = Query(None, alias="maxRating"),
    min_rating: int | None = Query(None, alias="minRating"),
    sentiment: str | None = None,
    topic: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ReviewResponse]:
    return await local_seo_service.list_reviews(
        db,
        ctx.site_id,
        location_id,
        paging,
        unanswered=unanswered,
        max_rating=max_rating,
        min_rating=min_rating,
        sentiment=sentiment,
        topic=topic,
        search=search,
    )


@router.patch("/local/reviews/{review_id}")
async def patch_review(
    review_id: str,
    body: ReviewPatchRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> ReviewResponse:
    return await local_seo_service.patch_review(db, ctx.site_id, review_id, body.reply_draft)


@router.get("/local/sync/state")
async def sync_state(
    db: AsyncSession = Depends(get_db), ctx: AuthContext = Depends(require_site)
) -> list[SyncStateLocation]:
    return await local_seo_service.sync_state(db, ctx.site_id)


@router.post("/local/sync/locations")
async def sync_locations(
    body: LocationsSyncRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LocationsSyncResponse:
    return await local_seo_service.sync_locations(db, ctx.user_id, ctx.site_id, body.locations)


@router.post("/local/locations/{location_id}/sync/metrics")
async def sync_metrics(
    location_id: str,
    body: MetricsSyncRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> UpsertResponse:
    return await local_seo_service.sync_metrics(
        db, ctx.user_id, ctx.site_id, location_id, body.rows
    )


@router.post("/local/locations/{location_id}/sync/search-terms")
async def sync_search_terms(
    location_id: str,
    body: SearchTermsSyncRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> UpsertResponse:
    return await local_seo_service.sync_search_terms(
        db, ctx.user_id, ctx.site_id, location_id, body.month, body.rows
    )


@router.post("/local/locations/{location_id}/sync/reviews")
async def sync_reviews(
    location_id: str,
    body: ReviewsSyncRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> UpsertResponse:
    return await local_seo_service.sync_reviews(
        db, ctx.user_id, ctx.site_id, location_id, body.reviews
    )
