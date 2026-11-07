from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.llm.models.llm_own_key import LlmOwnKey
from src.llm.schemas import OwnKeyRecord


class LlmOwnKeyRepository:
    async def list(self, db: AsyncSession, user_id: str) -> list[OwnKeyRecord]:
        rows = (await db.execute(select(LlmOwnKey).where(LlmOwnKey.user_id == user_id))).scalars()
        return [OwnKeyRecord.model_validate(r) for r in rows]

    async def get(self, db: AsyncSession, user_id: str, provider: str) -> OwnKeyRecord | None:
        row = await db.get(LlmOwnKey, (user_id, provider))
        return None if row is None else OwnKeyRecord.model_validate(row)

    async def upsert(
        self,
        db: AsyncSession,
        user_id: str,
        provider: str,
        key_sealed: str,
        preview: str,
        default_model: str,
    ) -> None:
        now = datetime.now(UTC)
        values = {
            "key_sealed": key_sealed,
            "preview": preview,
            "default_model": default_model,
            "updated_at": now,
        }
        await db.execute(
            insert(LlmOwnKey)
            .values(user_id=user_id, provider=provider, created_at=now, **values)
            .on_conflict_do_update(
                index_elements=[LlmOwnKey.user_id, LlmOwnKey.provider], set_=values
            )
        )
        await db.flush()

    async def delete(self, db: AsyncSession, user_id: str, provider: str) -> None:
        await db.execute(
            delete(LlmOwnKey).where(LlmOwnKey.user_id == user_id, LlmOwnKey.provider == provider)
        )
        await db.flush()


llm_own_keys = LlmOwnKeyRepository()
