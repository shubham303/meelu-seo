from collections.abc import Awaitable
from typing import TypeVar

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.connected_apps.catalog import SOCIAL
from src.connected_apps.composio import ComposioNotConfiguredError
from src.connected_apps.schemas import AppConnections
from src.connected_apps.service import connected_app_service
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.social.schemas import LinkedinPost, LinkedinPostCreate, TwitterPost, TwitterPostCreate
from src.social.service import social_service

router = APIRouter(prefix="/social")

T = TypeVar("T")


async def _guarded(work: Awaitable[T]) -> T:
    try:
        return await work
    except ComposioNotConfiguredError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/accounts")
async def list_accounts(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[AppConnections]:
    apps = await _guarded(connected_app_service.overview(db, ctx.user_id, ctx.site_id))
    return [a for a in apps if a.desk == SOCIAL.name]


@router.post("/twitter/posts", status_code=201)
async def publish_twitter_post(
    body: TwitterPostCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TwitterPost:
    return await _guarded(social_service.publish_twitter(db, ctx.user_id, ctx.site_id, body))


@router.get("/twitter/posts")
async def list_twitter_posts(
    background: BackgroundTasks,
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[TwitterPost]:
    found = await social_service.list_twitter(db, ctx.site_id, paging)
    stale = social_service.stale_ids(found.data)
    if stale:
        background.add_task(
            social_service.refresh_in_background, ctx.user_id, ctx.site_id, "twitter", stale
        )
    return found


@router.get("/twitter/posts/{post_id}")
async def get_twitter_post(
    post_id: str,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TwitterPost:
    post = await social_service.get_twitter(db, ctx.site_id, post_id)
    if social_service.is_stale(post):
        background.add_task(
            social_service.refresh_in_background, ctx.user_id, ctx.site_id, "twitter", [post.id]
        )
    return post


@router.post("/twitter/posts/{post_id}/refresh")
async def refresh_twitter_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TwitterPost:
    post = await social_service.get_twitter(db, ctx.site_id, post_id)
    return await social_service.refresh_twitter(db, ctx.user_id, ctx.site_id, post)


@router.delete("/twitter/posts/{post_id}")
async def delete_twitter_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    await social_service.delete(db, "twitter", ctx.site_id, post_id)
    return Response(status_code=204)


@router.post("/linkedin/posts", status_code=201)
async def publish_linkedin_post(
    body: LinkedinPostCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LinkedinPost:
    return await _guarded(social_service.publish_linkedin(db, ctx.user_id, ctx.site_id, body))


@router.get("/linkedin/posts")
async def list_linkedin_posts(
    background: BackgroundTasks,
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[LinkedinPost]:
    found = await social_service.list_linkedin(db, ctx.site_id, paging)
    stale = social_service.stale_ids(found.data)
    if stale:
        background.add_task(
            social_service.refresh_in_background, ctx.user_id, ctx.site_id, "linkedin", stale
        )
    return found


@router.get("/linkedin/posts/{post_id}")
async def get_linkedin_post(
    post_id: str,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LinkedinPost:
    post = await social_service.get_linkedin(db, ctx.site_id, post_id)
    if social_service.is_stale(post):
        background.add_task(
            social_service.refresh_in_background, ctx.user_id, ctx.site_id, "linkedin", [post.id]
        )
    return post


@router.post("/linkedin/posts/{post_id}/refresh")
async def refresh_linkedin_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LinkedinPost:
    post = await social_service.get_linkedin(db, ctx.site_id, post_id)
    return await social_service.refresh_linkedin(db, ctx.user_id, ctx.site_id, post)


@router.delete("/linkedin/posts/{post_id}")
async def delete_linkedin_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    await social_service.delete(db, "linkedin", ctx.site_id, post_id)
    return Response(status_code=204)
