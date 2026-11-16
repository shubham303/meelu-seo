from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import EVENT_LIMIT_MAX, RUN_LIMIT_MAX, DeskName, RunStatus
from src.agent_schedule.schemas import (
    DeskResponse,
    DesksUpdateRequest,
    DeskUpdateRequest,
    RunCreateRequest,
    RunEventsPage,
    RunFilters,
    RunPage,
    RunRecord,
    RunScope,
    RunSummary,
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


def run_scope(
    desk: list[DeskName] | None = Query(None),
    agent: list[str] | None = Query(None),
    created_after: datetime | None = Query(None, alias="createdAfter"),
    created_before: datetime | None = Query(None, alias="createdBefore"),
) -> RunScope:
    return RunScope(
        desk=desk, agent=agent, created_after=created_after, created_before=created_before
    )


@router.get("/site/agent-runs")
async def list_runs(
    status: list[RunStatus] | None = Query(None),
    limit: int = Query(20, ge=1, le=RUN_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    scope: RunScope = Depends(run_scope),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunPage:
    filters = RunFilters(**scope.model_dump(), status=status, limit=limit, offset=offset)
    return await agent_schedule_service.list_runs(db, ctx.site_id, filters)


@router.get("/site/agent-runs/summary")
async def summarize_runs(
    scope: RunScope = Depends(run_scope),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunSummary:
    return await agent_schedule_service.summarize_runs(db, ctx.site_id, scope)


@router.post("/site/agent-runs", status_code=201)
async def queue_run(
    body: RunCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunRecord:
    return await agent_schedule_service.queue_run(db, ctx.user_id, ctx.site_id, body.agent_key)


@router.get("/site/agent-runs/{run_id}")
async def get_run(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunRecord:
    return await agent_schedule_service.get_run(db, ctx.site_id, run_id)


@router.post("/site/agent-runs/{run_id}/stop")
async def stop_run(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunRecord:
    return await agent_schedule_service.stop_run(db, ctx.site_id, run_id)


@router.get("/site/agent-runs/{run_id}/events")
async def list_run_events(
    run_id: str,
    after: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=EVENT_LIMIT_MAX),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> RunEventsPage:
    return await agent_schedule_service.run_events(db, ctx.site_id, run_id, after, limit)
