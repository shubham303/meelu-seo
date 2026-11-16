from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.admin.schemas import (
    AddCreditsRequest,
    AdminMe,
    AdminRun,
    AdminRunEventsPage,
    AdminRunFilters,
    AdminRunPage,
    AdminRunScope,
    AdminSitePage,
    AdminUser,
    AdminUserPage,
    AgentPatchRequest,
    AgentStats,
    SpendResponse,
)
from src.agent_schedule.admin.service import admin_service
from src.agent_schedule.constants import EVENT_LIMIT_MAX, RUN_LIMIT_MAX, DeskName, RunStatus
from src.agent_schedule.schemas import RunCreateRequest, RunSummary
from src.auth import current_user_id
from src.core.database import get_db

router = APIRouter(prefix="/admin")


async def require_admin(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> str:
    await admin_service.require_admin(db, user_id)
    return user_id


@router.get("/me")
async def me(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> AdminMe:
    return AdminMe(admin=await admin_service.is_admin(db, user_id))


@router.get("/agents", dependencies=[Depends(require_admin)])
async def list_agents(db: AsyncSession = Depends(get_db)) -> list[AgentStats]:
    return await admin_service.agents(db)


@router.patch("/agents/{key}", dependencies=[Depends(require_admin)])
async def patch_agent(
    key: str, body: AgentPatchRequest, db: AsyncSession = Depends(get_db)
) -> AgentStats:
    return await admin_service.patch_agent(db, key, body)


def run_scope(
    q: str | None = Query(None, max_length=200),
    user_id: str | None = Query(None, alias="userId"),
    site_id: str | None = Query(None, alias="siteId"),
    desk: list[DeskName] | None = Query(None),
    agent: list[str] | None = Query(None),
    created_after: datetime | None = Query(None, alias="createdAfter"),
    created_before: datetime | None = Query(None, alias="createdBefore"),
) -> AdminRunScope:
    return AdminRunScope(
        q=q,
        user_id=user_id,
        site_id=site_id,
        desk=desk,
        agent=agent,
        created_after=created_after,
        created_before=created_before,
    )


@router.get("/runs", dependencies=[Depends(require_admin)])
async def list_runs(
    status: list[RunStatus] | None = Query(None),
    limit: int = Query(50, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    scope: AdminRunScope = Depends(run_scope),
    db: AsyncSession = Depends(get_db),
) -> AdminRunPage:
    filters = AdminRunFilters(**scope.model_dump(), status=status, limit=limit, offset=offset)
    return await admin_service.runs(db, filters)


@router.get("/runs/summary", dependencies=[Depends(require_admin)])
async def summarize_runs(
    scope: AdminRunScope = Depends(run_scope), db: AsyncSession = Depends(get_db)
) -> RunSummary:
    return await admin_service.summarize_runs(db, scope)


@router.get("/runs/{run_id}", dependencies=[Depends(require_admin)])
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)) -> AdminRun:
    return await admin_service.run(db, run_id)


@router.post("/runs/{run_id}/stop", dependencies=[Depends(require_admin)])
async def stop_run(run_id: str, db: AsyncSession = Depends(get_db)) -> AdminRun:
    return await admin_service.stop_run(db, run_id)


@router.get("/runs/{run_id}/events", dependencies=[Depends(require_admin)])
async def list_run_events(
    run_id: str,
    after: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=EVENT_LIMIT_MAX),
    db: AsyncSession = Depends(get_db),
) -> AdminRunEventsPage:
    return await admin_service.run_events(db, run_id, after, limit)


@router.post("/sites/{site_id}/agent-runs", status_code=201, dependencies=[Depends(require_admin)])
async def queue_run(
    site_id: str, body: RunCreateRequest, db: AsyncSession = Depends(get_db)
) -> AdminRun:
    return await admin_service.queue_run(db, site_id, body.agent_key)


@router.get("/users", dependencies=[Depends(require_admin)])
async def list_users(
    limit: int = Query(50, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> AdminUserPage:
    return await admin_service.users(db, limit, offset)


@router.post("/users/{user_id}/credits", dependencies=[Depends(require_admin)])
async def add_credits(
    user_id: str, body: AddCreditsRequest, db: AsyncSession = Depends(get_db)
) -> AdminUser:
    return await admin_service.add_credits(db, user_id, body)


@router.get("/sites", dependencies=[Depends(require_admin)])
async def list_sites(
    q: str | None = Query(None, max_length=200),
    limit: int = Query(50, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> AdminSitePage:
    return await admin_service.sites(db, q, limit, offset)


@router.get("/spend", dependencies=[Depends(require_admin)])
async def spend(
    days: int = Query(30, ge=1, le=365), db: AsyncSession = Depends(get_db)
) -> SpendResponse:
    return await admin_service.spend(db, days)
