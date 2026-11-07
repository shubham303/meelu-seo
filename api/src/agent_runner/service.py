from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_runner.repositories.runner_keys import agent_runner_keys
from src.agent_runner.repositories.tasks import agent_tasks
from src.agent_runner.schemas import (
    AgentTaskCreateRequest,
    AgentTaskRecord,
    AgentTaskUpdateRequest,
)
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.sealed import seal, unseal
from src.keys.repository import api_keys
from src.settings import settings
from src.sites.repository import sites

RUNNER_KEY_NAME = "Web agent"


class AgentTaskService:
    async def list_tasks(
        self, db: AsyncSession, user_id: str, site_id: str | None, paging: PaginationParams
    ) -> PaginatedApiResponse[AgentTaskRecord]:
        cutoff = datetime.now(UTC) - timedelta(days=settings.agent_runner_tasks_max_age_days)
        await agent_tasks.delete_stale(db, user_id, cutoff, settings.agent_runner_tasks_kept)
        return await agent_tasks.page(db, user_id, site_id, paging)

    async def get_task(self, db: AsyncSession, user_id: str, task_id: str) -> AgentTaskRecord:
        record = await agent_tasks.get(db, user_id, task_id)
        if record is None:
            raise HTTPException(404, "Not found")
        return record

    async def create_task(
        self, db: AsyncSession, user_id: str, body: AgentTaskCreateRequest
    ) -> AgentTaskRecord:
        site_id = None if body.global_ else body.site_id
        if site_id is not None and await sites.get(db, user_id, site_id) is None:
            raise HTTPException(404, f"No website {site_id} in this workspace.")
        if await agent_tasks.exists(db, body.id):
            raise HTTPException(409, f"A task {body.id} already exists.")
        return await agent_tasks.create(
            db,
            user_id,
            {
                "id": body.id,
                "site_id": site_id,
                "task_key": body.key,
                "title": body.title.strip(),
                "action": body.endpoint,
                "empty_hint": body.empty_hint,
                "draft": body.draft,
                "params": body.params,
                "suggestions": body.suggestions,
                "is_global": body.global_,
                "auto_start": body.auto_start,
                "prompt_surface": body.prompt_surface,
            },
        )

    async def update_task(
        self, db: AsyncSession, user_id: str, task_id: str, body: AgentTaskUpdateRequest
    ) -> AgentTaskRecord:
        await self.get_task(db, user_id, task_id)
        values = {
            k: v
            for k, v in {
                "status": body.status,
                "done": body.done,
                "sdk_session_id": body.session_id,
                "items": body.items,
            }.items()
            if v is not None
        }
        return await agent_tasks.update(db, user_id, task_id, values)

    async def delete_task(self, db: AsyncSession, user_id: str, task_id: str) -> AgentTaskRecord:
        record = await self.get_task(db, user_id, task_id)
        await agent_tasks.delete(db, user_id, task_id)
        return record


class RunnerKeyService:
    async def workspace_key(self, db: AsyncSession, user_id: str) -> str:
        sealed = await agent_runner_keys.get_sealed(db, user_id)
        raw = unseal(sealed) if sealed else None
        if raw is not None and await api_keys.find_owner(db, raw) is not None:
            return raw
        if sealed is not None:
            await agent_runner_keys.delete(db, user_id)
        created = await api_keys.create(db, user_id, RUNNER_KEY_NAME)
        if await agent_runner_keys.insert_if_missing(
            db, user_id, created.key.id, seal(created.raw)
        ):
            return created.raw
        await api_keys.delete(db, user_id, created.key.id)
        winner = await agent_runner_keys.get_sealed(db, user_id)
        raw = unseal(winner) if winner else None
        if raw is None:
            raise HTTPException(503, "Could not prepare the agent's workspace key. Try again.")
        return raw


agent_task_service = AgentTaskService()
runner_key_service = RunnerKeyService()
