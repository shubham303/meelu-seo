from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.seo.cannibalization.schemas import CannibalizedQueriesResponse, NearDuplicatesResponse
from src.seo.cannibalization.service import cannibalization_service

router = APIRouter()


@router.get("/site/seo/cannibalization/queries")
async def cannibalized_queries(
    days: int | None = Query(None),
    search: str | None = Query(None),
    limit: int | None = Query(None),
    offset: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CannibalizedQueriesResponse:
    return await cannibalization_service.queries(
        db, ctx.user_id, ctx.site_id, days=days, search=search, limit=limit, offset=offset
    )


@router.get("/site/seo/cannibalization/duplicates")
async def near_duplicates(
    limit: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> NearDuplicatesResponse:
    return await cannibalization_service.near_duplicates(db, ctx.user_id, ctx.site_id, limit)
