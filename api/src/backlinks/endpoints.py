from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.backlinks.schemas import (
    BacklinkDomainRemoved,
    BacklinkDomainRequest,
    BacklinkOpportunity,
    BacklinksFetched,
    BacklinkSummary,
    BacklinkTarget,
    DomainsRequest,
    OpportunitiesDismissed,
    OwnBacklink,
)
from src.backlinks.service import backlink_service
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.providers.registry import Caller
from src.sites.service import site_service

router = APIRouter(prefix="/site/backlinks")


@router.post("/fetch")
async def fetch_backlinks(
    body: DomainsRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> BacklinksFetched:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    return await backlink_service.fetch(
        db,
        Caller(user_id=ctx.user_id, site_id=ctx.site_id),
        ctx.user_id,
        ctx.site_id,
        site.domain,
        body.domains,
    )


@router.get("/targets")
async def list_targets(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[BacklinkTarget]:
    return await backlink_service.targets(db, ctx.site_id)


@router.get("/opportunities")
async def list_opportunities(
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[BacklinkOpportunity]:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    return await backlink_service.opportunities(db, ctx.site_id, site.domain, paging)


@router.post("/opportunities/dismiss")
async def dismiss_opportunities(
    body: DomainsRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> OpportunitiesDismissed:
    return await backlink_service.dismiss_opportunities(db, ctx.site_id, body.domains)


@router.get("/own")
async def list_own(
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[OwnBacklink]:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    return await backlink_service.own(db, ctx.site_id, site.domain, paging)


@router.get("/summary")
async def get_summary(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> BacklinkSummary:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    return await backlink_service.summary(db, ctx.site_id, site.domain)


@router.delete("/domains/{domain}")
async def remove_domain(
    domain: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> BacklinkDomainRemoved:
    body = BacklinkDomainRequest(domain=domain)
    return await backlink_service.remove_domain(db, ctx.site_id, body.domain)
