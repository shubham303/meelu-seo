from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_runner.models.agent_runner_key import AgentRunnerKey


class AgentRunnerKeyRepository:
    async def get_sealed(self, db: AsyncSession, user_id: str) -> str | None:
        return (
            await db.execute(
                select(AgentRunnerKey.key_sealed).where(AgentRunnerKey.user_id == user_id)
            )
        ).scalar_one_or_none()

    async def insert_if_missing(
        self, db: AsyncSession, user_id: str, api_key_id: str, key_sealed: str
    ) -> bool:
        result = await db.execute(
            insert(AgentRunnerKey)
            .values(
                user_id=user_id,
                api_key_id=api_key_id,
                key_sealed=key_sealed,
                created_at=datetime.now(UTC),
            )
            .on_conflict_do_nothing(index_elements=[AgentRunnerKey.user_id])
            .returning(AgentRunnerKey.user_id)
        )
        await db.flush()
        return result.first() is not None

    async def delete(self, db: AsyncSession, user_id: str) -> None:
        await db.execute(delete(AgentRunnerKey).where(AgentRunnerKey.user_id == user_id))
        await db.flush()


agent_runner_keys = AgentRunnerKeyRepository()
