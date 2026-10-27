from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.seo.seo_suggestions.constants import SuggestionPriority, SuggestionState
from src.seo.seo_suggestions.schemas import (
    SuggestionCreateRequest,
    SuggestionDeleted,
    SuggestionFilters,
    SuggestionRecord,
    SuggestionUpdateRequest,
)
from src.seo.seo_suggestions.service import seo_suggestion_service

router = APIRouter()


@router.get("/site/seo/suggestions")
async def list_suggestions(
    state: SuggestionState | None = Query(None),
    priority: SuggestionPriority | None = Query(None),
    has_report: bool | None = Query(None, alias="hasReport"),
    report_id: str | None = Query(None, alias="reportId"),
    search: str | None = Query(None),
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[SuggestionRecord]:
    filters = SuggestionFilters(
        state=state, priority=priority, has_report=has_report, report_id=report_id, search=search
    )
    return await seo_suggestion_service.list(db, ctx.site_id, filters, paging)


@router.post("/site/seo/suggestions", status_code=201)
async def create_suggestion(
    body: SuggestionCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SuggestionRecord:
    return await seo_suggestion_service.create(db, ctx.user_id, ctx.site_id, body)


@router.get("/site/seo/suggestions/{suggestion_id}")
async def get_suggestion(
    suggestion_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SuggestionRecord:
    return await seo_suggestion_service.get(db, ctx.site_id, suggestion_id)


@router.patch("/site/seo/suggestions/{suggestion_id}")
async def update_suggestion(
    suggestion_id: str,
    body: SuggestionUpdateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SuggestionRecord:
    return await seo_suggestion_service.update(db, ctx.user_id, ctx.site_id, suggestion_id, body)


@router.delete("/site/seo/suggestions/{suggestion_id}")
async def delete_suggestion(
    suggestion_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SuggestionDeleted:
    return await seo_suggestion_service.delete(db, ctx.site_id, suggestion_id)
