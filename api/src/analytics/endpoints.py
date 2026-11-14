from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.analytics.schemas.insights import (
    InsightArea,
    InsightCreateRequest,
    InsightDeleted,
    InsightFilters,
    InsightKind,
    InsightRecord,
    InsightState,
    InsightUpdateRequest,
)
from src.analytics.service import analytics_insight_service
from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params

router = APIRouter()


@router.get("/analytics/insights")
async def list_insights(
    area: InsightArea | None = Query(None),
    kind: InsightKind | None = Query(None),
    state: InsightState | None = Query(None),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[InsightRecord]:
    filters = InsightFilters(area=area, kind=kind, state=state)
    return await analytics_insight_service.list(db, ctx.site_id, filters, paging)


@router.post("/analytics/insights", status_code=201)
async def create_insight(
    body: InsightCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> InsightRecord:
    return await analytics_insight_service.create(db, ctx.user_id, ctx.site_id, body)


@router.get("/analytics/insights/{insight_id}")
async def get_insight(
    insight_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> InsightRecord:
    return await analytics_insight_service.get(db, ctx.site_id, insight_id)


@router.patch("/analytics/insights/{insight_id}")
async def update_insight(
    insight_id: str,
    body: InsightUpdateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> InsightRecord:
    return await analytics_insight_service.update(db, ctx.site_id, insight_id, body)


@router.delete("/analytics/insights/{insight_id}")
async def delete_insight(
    insight_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> InsightDeleted:
    return await analytics_insight_service.delete(db, ctx.site_id, insight_id)
