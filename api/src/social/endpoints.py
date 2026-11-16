from collections.abc import Awaitable
from typing import Any, TypeVar

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.connected_apps.catalog import SOCIAL
from src.connected_apps.composio import ComposioNotConfiguredError
from src.connected_apps.schemas import AppConnections
from src.connected_apps.service import connected_app_service
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.social.schemas import (
    DraftState,
    LinkedinPost,
    LinkedinPostCreate,
    Platform,
    RedditPost,
    RedditPostCreate,
    SocialDraft,
    SocialDraftCreate,
    SocialDraftPost,
    SocialDraftUpdate,
    TwitterPost,
    TwitterPostCreate,
)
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


@router.post("/linkedin/posts", status_code=201)
async def publish_linkedin_post(
    body: LinkedinPostCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> LinkedinPost:
    return await _guarded(social_service.publish_linkedin(db, ctx.user_id, ctx.site_id, body))


@router.post("/reddit/posts", status_code=201)
async def publish_reddit_post(
    body: RedditPostCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RedditPost:
    return await _guarded(social_service.publish_reddit(db, ctx.user_id, ctx.site_id, body))


@router.get("/drafts")
async def list_drafts(
    state: DraftState | None = Query(default=None),
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[SocialDraft]:
    return await social_service.list_drafts(db, ctx.site_id, state, paging)


@router.post("/drafts", status_code=201)
async def create_draft(
    body: SocialDraftCreate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SocialDraft:
    return await social_service.create_draft(db, ctx.user_id, ctx.site_id, body)


@router.get("/drafts/{draft_id}")
async def get_draft(
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SocialDraft:
    return await social_service.get_draft(db, ctx.site_id, draft_id)


@router.patch("/drafts/{draft_id}")
async def update_draft(
    draft_id: str,
    body: SocialDraftUpdate,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SocialDraft:
    return await social_service.update_draft(db, ctx.site_id, draft_id, body)


@router.delete("/drafts/{draft_id}")
async def delete_draft(
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    await social_service.delete_draft(db, ctx.site_id, draft_id)
    return Response(status_code=204)


@router.post("/drafts/{draft_id}/post")
async def post_draft(
    draft_id: str,
    body: SocialDraftPost,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SocialDraft:
    return await _guarded(social_service.post_draft(db, ctx.user_id, ctx.site_id, draft_id, body))


@router.get("/{platform}/posts")
async def list_posts(
    platform: Platform,
    background: BackgroundTasks,
    paging: PaginationParams = Depends(get_pagination_params),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> PaginatedApiResponse[Any]:
    found = await social_service.list_posts(db, platform, ctx.site_id, paging)
    stale = social_service.stale_ids(found.data)
    if stale:
        background.add_task(
            social_service.refresh_in_background, ctx.user_id, ctx.site_id, platform, stale
        )
    return found


@router.get("/{platform}/posts/{post_id}")
async def get_post(
    platform: Platform,
    post_id: str,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TwitterPost | LinkedinPost | RedditPost:
    post = await social_service.get_post(db, platform, ctx.site_id, post_id)
    if social_service.is_stale(post):
        background.add_task(
            social_service.refresh_in_background, ctx.user_id, ctx.site_id, platform, [post.id]
        )
    return post


@router.post("/{platform}/posts/{post_id}/refresh")
async def refresh_post(
    platform: Platform,
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TwitterPost | LinkedinPost | RedditPost:
    post = await social_service.get_post(db, platform, ctx.site_id, post_id)
    return await social_service.refresh(db, ctx.user_id, ctx.site_id, platform, post)


@router.delete("/{platform}/posts/{post_id}")
async def delete_post(
    platform: Platform,
    post_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> Response:
    await social_service.delete(db, platform, ctx.site_id, post_id)
    return Response(status_code=204)
