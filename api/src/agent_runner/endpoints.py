from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_runner.schemas import (
    AgentTaskCreateRequest,
    AgentTaskDeleteResponse,
    AgentTaskDetailResponse,
    AgentTaskResponse,
    AgentTaskUpdateRequest,
)
from src.agent_runner.service import agent_task_service
from src.auth import current_user_id
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params

router = APIRouter(prefix="/agent/tasks")


@router.get("")
async def list_agent_tasks(
    site_id: str | None = Query(None, alias="siteId"),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[AgentTaskResponse]:
    page = await agent_task_service.list_tasks(db, user_id, site_id, paging)
    return PaginatedApiResponse[AgentTaskResponse](
        data=[AgentTaskResponse.model_validate(t) for t in page.data],
        pagination=page.pagination,
    )


@router.post("", status_code=201)
async def create_agent_task(
    body: AgentTaskCreateRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> AgentTaskDetailResponse:
    record = await agent_task_service.create_task(db, user_id, body)
    return AgentTaskDetailResponse.model_validate(record)


@router.get("/{task_id}")
async def get_agent_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> AgentTaskDetailResponse:
    record = await agent_task_service.get_task(db, user_id, task_id)
    return AgentTaskDetailResponse.model_validate(record)


@router.patch("/{task_id}")
async def update_agent_task(
    task_id: str,
    body: AgentTaskUpdateRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> AgentTaskDetailResponse:
    record = await agent_task_service.update_task(db, user_id, task_id, body)
    return AgentTaskDetailResponse.model_validate(record)


@router.delete("/{task_id}")
async def delete_agent_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> AgentTaskDeleteResponse:
    record = await agent_task_service.delete_task(db, user_id, task_id)
    return AgentTaskDeleteResponse(id=record.id)
