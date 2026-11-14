from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import RUN_LIMIT_MAX, RunStatus
from src.agent_schedule.schemas import (
    DeskResponse,
    DesksUpdateRequest,
    DeskUpdateRequest,
    RunCreateRequest,
    RunFilters,
    RunPage,
    RunRecord,
)
from src.agent_schedule.service import agent_schedule_service
from src.auth import AuthContext, require_site
from src.core.database import get_db

router = APIRouter()


@router.get("/site/desks")
async def list_desks(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[DeskResponse]:
    return await agent_schedule_service.list_desks(db, ctx.site_id)


@router.put("/site/desks")
async def set_desks(
    body: DesksUpdateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[DeskResponse]:
    return await agent_schedule_service.set_desks(db, ctx.user_id, ctx.site_id, body.desks)


@router.put("/site/desks/{desk}")
async def set_desk(
    desk: str,
    body: DeskUpdateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> DeskResponse:
    return await agent_schedule_service.set_desk(db, ctx.user_id, ctx.site_id, desk, body.enabled)


@router.get("/site/agent-runs")
async def list_runs(
    status: RunStatus | None = Query(None),
    limit: int = Query(20, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunPage:
    filters = RunFilters(status=status, limit=limit, offset=offset)
    return await agent_schedule_service.list_runs(db, ctx.site_id, filters)


@router.post("/site/agent-runs", status_code=201)
async def queue_run(
    body: RunCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunRecord:
    return await agent_schedule_service.queue_run(db, ctx.user_id, ctx.site_id, body.agent_key)
