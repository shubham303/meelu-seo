from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.admin.schemas import (
    AddCreditsRequest,
    AdminMe,
    AdminRunFilters,
    AdminRunPage,
    AdminSitePage,
    AdminUser,
    AdminUserPage,
    AgentPatchRequest,
    AgentStats,
    SpendResponse,
)
from src.agent_schedule.admin.service import admin_service
from src.agent_schedule.constants import RUN_LIMIT_MAX, RunStatus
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


@router.get("/runs", dependencies=[Depends(require_admin)])
async def list_runs(
    status: RunStatus | None = Query(None),
    limit: int = Query(50, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> AdminRunPage:
    return await admin_service.runs(db, AdminRunFilters(status=status, limit=limit, offset=offset))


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
    limit: int = Query(50, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> AdminSitePage:
    return await admin_service.sites(db, limit, offset)


@router.get("/spend", dependencies=[Depends(require_admin)])
async def spend(
    days: int = Query(30, ge=1, le=365), db: AsyncSession = Depends(get_db)
) -> SpendResponse:
    return await admin_service.spend(db, days)
