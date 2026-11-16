from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.providers.registry import Caller
from src.seo.keyword_ideas.schemas import KeywordIdeas, KeywordIdeasRequest
from src.seo.keyword_ideas.service import keyword_ideas_service
from src.seo.market import markets
from src.sites.service import site_service

router = APIRouter()


@router.post("/site/seo/keyword-ideas")
async def keyword_ideas(
    body: KeywordIdeasRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> KeywordIdeas:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    try:
        market = markets(site.markets, site.language, body.location_code)[0]
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    await db.commit()
    return await keyword_ideas_service.find(
        Caller(user_id=ctx.user_id, site_id=ctx.site_id), body, market
    )
