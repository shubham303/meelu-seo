from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.page_renders.schemas import (
    RENDER_DEVICES,
    PageRenderCreateRequest,
    PageRenderResponse,
    RenderStatusResponse,
)
from src.page_renders.service import page_render_service

router = APIRouter()


def render_device(device: str = Query("desktop")) -> str:
    if device not in RENDER_DEVICES:
        raise HTTPException(400, f"device must be one of {', '.join(RENDER_DEVICES)}.")
    return device


@router.get("/site/page-renders/status")
async def render_status(
    device: str = Depends(render_device),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RenderStatusResponse:
    return RenderStatusResponse(
        status=await page_render_service.status(db, ctx.user_id, ctx.site_id, device)
    )


@router.get("/site/page-renders")
async def get_page_render(
    page_id: str = Query(..., alias="pageId", min_length=1),
    device: str = Depends(render_device),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PageRenderResponse:
    return PageRenderResponse.model_validate(
        await page_render_service.get_page_render(db, ctx.user_id, ctx.site_id, page_id, device)
    )


@router.post("/site/page-renders", status_code=201)
async def save_page_render(
    body: PageRenderCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PageRenderResponse:
    saved = await page_render_service.save_page_render(db, ctx.user_id, ctx.site_id, body)
    return PageRenderResponse.model_validate(saved)


@router.delete("/site/page-renders", status_code=204)
async def delete_page_render(
    page_id: str = Query(..., alias="pageId", min_length=1),
    device: str = Depends(render_device),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    await page_render_service.delete_page_render(db, ctx.user_id, ctx.site_id, page_id, device)
    return Response(status_code=204)
