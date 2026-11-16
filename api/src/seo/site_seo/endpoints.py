from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.providers.registry import Caller
from src.seo.market import markets
from src.seo.site_seo.schemas import (
    CompareRequest,
    CompetitorComparison,
    CompetitorRecord,
    CompetitorsChange,
    DomainsRequest,
)
from src.seo.site_seo.service import site_seo_service
from src.sites.service import site_service

router = APIRouter()


@router.get("/site/seo/competitors")
async def list_competitors(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[CompetitorRecord]:
    return await site_seo_service.list_competitors(db, ctx.site_id)


@router.post("/site/seo/competitors")
async def add_competitors(
    body: DomainsRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CompetitorsChange:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    return await site_seo_service.add_competitors(
        db,
        Caller(user_id=ctx.user_id, site_id=ctx.site_id),
        ctx.user_id,
        ctx.site_id,
        site.domain,
        body.domains,
    )


@router.post("/site/seo/competitors/compare")
async def compare_competitors(
    body: CompareRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CompetitorComparison:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    try:
        market = markets(site.markets, site.language, body.location_code)[0]
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return await site_seo_service.compare(
        db, Caller(user_id=ctx.user_id, site_id=ctx.site_id), ctx.site_id, body, market
    )


@router.delete("/site/seo/competitors/{competitor_id}")
async def delete_competitor(
    competitor_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    await site_seo_service.delete_competitor(db, ctx.site_id, competitor_id)
    return Response(status_code=204)
