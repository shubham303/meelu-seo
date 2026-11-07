from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_runner.models.agent_task import AgentTask
from src.agent_runner.schemas import AgentTaskRecord
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService


class AgentTaskRepository:
    async def page(
        self, db: AsyncSession, user_id: str, site_id: str | None, paging: PaginationParams
    ) -> PaginatedApiResponse[AgentTaskRecord]:
        conds: list[Any] = [AgentTask.user_id == user_id]
        if site_id is not None:
            conds.append((AgentTask.site_id == site_id) | AgentTask.site_id.is_(None))
        query = select(AgentTask).where(*conds).order_by(AgentTask.created_at.desc())
        return await PaginationService.paginate_query(
            db, query, paging.page, paging.page_size, AgentTaskRecord
        )

    async def get(self, db: AsyncSession, user_id: str, task_id: str) -> AgentTaskRecord | None:
        row = (
            await db.execute(
                select(AgentTask).where(AgentTask.user_id == user_id, AgentTask.id == task_id)
            )
        ).scalar_one_or_none()
        return None if row is None else AgentTaskRecord.model_validate(row)

    async def exists(self, db: AsyncSession, task_id: str) -> bool:
        return (await db.get(AgentTask, task_id)) is not None

    async def create(
        self, db: AsyncSession, user_id: str, values: dict[str, Any]
    ) -> AgentTaskRecord:
        now = datetime.now(UTC)
        row = AgentTask(user_id=user_id, created_at=now, updated_at=now, **values)
        db.add(row)
        await db.flush()
        return AgentTaskRecord.model_validate(row)

    async def update(
        self, db: AsyncSession, user_id: str, task_id: str, values: dict[str, Any]
    ) -> AgentTaskRecord:
        row = (
            await db.execute(
                update(AgentTask)
                .where(AgentTask.user_id == user_id, AgentTask.id == task_id)
                .values(**values, updated_at=datetime.now(UTC))
                .returning(AgentTask)
            )
        ).scalar_one()
        return AgentTaskRecord.model_validate(row)

    async def delete(self, db: AsyncSession, user_id: str, task_id: str) -> None:
        await db.execute(
            delete(AgentTask).where(AgentTask.user_id == user_id, AgentTask.id == task_id)
        )
        await db.flush()

    async def delete_stale(
        self, db: AsyncSession, user_id: str, before: datetime, keep: int
    ) -> None:
        kept = (
            select(AgentTask.id)
            .where(AgentTask.user_id == user_id)
            .order_by(AgentTask.created_at.desc())
            .limit(keep)
        )
        await db.execute(
            delete(AgentTask).where(
                AgentTask.user_id == user_id,
                (AgentTask.created_at < before) | AgentTask.id.not_in(kept),
            )
        )
        await db.flush()


agent_tasks = AgentTaskRepository()
