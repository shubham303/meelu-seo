from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Select, delete, func, insert, literal_column, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import (
    DEFINITION_ID_PREFIX,
    QUEUED,
    RUN_ID_PREFIX,
    SITE_DESK_ID_PREFIX,
    WAITING,
)
from src.agent_schedule.models import AgentDefinition, SiteAgentRun, SiteAgentRunEvent, SiteDesk
from src.agent_schedule.schemas import (
    DefinitionChanges,
    DefinitionRecord,
    RunChanges,
    RunEvent,
    RunEventDraft,
    RunOwned,
    RunRecord,
    RunScope,
    SiteDeskRecord,
)
from src.core.ids import uid

CLAIM_LOCK = "agent_schedule:claim"
FAIR_CLAIM = """
with by_site as (
    select site_id, count(*) as n from site_agent_runs where status = 'running' group by site_id
),
by_user as (
    select user_id, count(*) as n from site_agent_runs where status = 'running' group by user_id
)
select q.id from site_agent_runs q
left join by_site s on s.site_id = q.site_id
left join by_user u on u.user_id = q.user_id
where q.status = 'queued' and coalesce(s.n, 0) < :per_site
order by coalesce(s.n, 0), coalesce(u.n, 0), q.seq
limit 1
for update of q skip locked
"""

SEED_OWNED_FIELDS = (
    "desk",
    "name",
    "job",
    "action",
    "check",
    "writes",
    "needs",
    "desks",
    "providers",
    "web",
)


class AgentDefinitionRepository:
    async def all(self, db: AsyncSession) -> list[DefinitionRecord]:
        rows = await db.scalars(select(AgentDefinition).order_by(AgentDefinition.seq.asc()))
        return [DefinitionRecord.model_validate(r) for r in rows]

    async def get(self, db: AsyncSession, key: str) -> DefinitionRecord | None:
        row = await db.scalar(select(AgentDefinition).where(AgentDefinition.key == key))
        return None if row is None else DefinitionRecord.model_validate(row)

    async def delete_except(self, db: AsyncSession, keys: list[str]) -> list[str]:
        gone = list(
            (
                await db.execute(
                    delete(AgentDefinition)
                    .where(AgentDefinition.key.not_in(keys))
                    .returning(AgentDefinition.key)
                )
            )
            .scalars()
            .all()
        )
        if gone:
            await db.execute(delete(SiteAgentRun).where(SiteAgentRun.agent_key.in_(gone)))
        return gone

    async def upsert_seed(self, db: AsyncSession, values: list[dict[str, Any]]) -> int:
        if not values:
            return 0
        rows = [{"id": uid(DEFINITION_ID_PREFIX), **v} for v in values]
        stmt = pg_insert(AgentDefinition).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["key"],
            set_={f: stmt.excluded[f] for f in SEED_OWNED_FIELDS},
        ).returning(AgentDefinition.key)
        return len((await db.execute(stmt)).scalars().all())

    async def update(
        self, db: AsyncSession, key: str, changes: DefinitionChanges
    ) -> DefinitionRecord | None:
        values = changes.model_dump(exclude_none=True)
        values["updated_at"] = datetime.now(UTC)
        stmt = (
            update(AgentDefinition)
            .where(AgentDefinition.key == key)
            .values(**values)
            .returning(AgentDefinition)
        )
        row = (await db.execute(stmt)).scalars().first()
        return None if row is None else DefinitionRecord.model_validate(row)


class SiteDeskRepository:
    async def for_site(self, db: AsyncSession, site_id: str) -> list[SiteDeskRecord]:
        rows = await db.scalars(
            select(SiteDesk).where(SiteDesk.site_id == site_id).order_by(SiteDesk.seq.asc())
        )
        return [SiteDeskRecord.model_validate(r) for r in rows]

    async def upsert(
        self, db: AsyncSession, user_id: str, site_id: str, desk: str, enabled: bool
    ) -> SiteDeskRecord:
        now = datetime.now(UTC)
        stmt = (
            pg_insert(SiteDesk)
            .values(
                id=uid(SITE_DESK_ID_PREFIX),
                user_id=user_id,
                site_id=site_id,
                desk=desk,
                enabled=enabled,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_update(
                constraint="site_desks_site_desk_key",
                set_={"enabled": enabled, "updated_at": now},
            )
            .returning(SiteDesk)
        )
        return SiteDeskRecord.model_validate((await db.execute(stmt)).scalars().one())

    async def disabled_pairs(
        self, db: AsyncSession, site_ids: list[str] | None = None
    ) -> set[tuple[str, str]]:
        query = select(SiteDesk.site_id, SiteDesk.desk).where(SiteDesk.enabled.is_(False))
        if site_ids is not None:
            query = query.where(SiteDesk.site_id.in_(site_ids))
        rows = await db.execute(query)
        return {(r.site_id, r.desk) for r in rows}

    async def count_disabled_by_desk(self, db: AsyncSession) -> dict[str, int]:
        rows = await db.execute(
            select(SiteDesk.desk, func.count())
            .where(SiteDesk.enabled.is_(False))
            .group_by(SiteDesk.desk)
        )
        return {desk: int(n) for desk, n in rows}


class SiteAgentRunRepository:
    async def create(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        agent_key: str,
        version: int,
    ) -> RunRecord | None:
        now = datetime.now(UTC)
        stmt = (
            pg_insert(SiteAgentRun)
            .values(
                id=uid(RUN_ID_PREFIX),
                user_id=user_id,
                site_id=site_id,
                agent_key=agent_key,
                definition_version=version,
                status=QUEUED,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing()
            .returning(SiteAgentRun)
        )
        row = (await db.execute(stmt)).scalars().first()
        return None if row is None else RunRecord.model_validate(row)

    async def get(self, db: AsyncSession, run_id: str) -> RunOwned | None:
        row = await db.scalar(select(SiteAgentRun).where(SiteAgentRun.id == run_id))
        return None if row is None else RunOwned.model_validate(row)

    async def get_on_site(self, db: AsyncSession, site_id: str, run_id: str) -> RunRecord | None:
        row = await db.scalar(
            select(SiteAgentRun).where(SiteAgentRun.id == run_id, SiteAgentRun.site_id == site_id)
        )
        return None if row is None else RunRecord.model_validate(row)

    def _scoped(self, query: Select, site_id: str | None, scope: RunScope) -> Select:
        if site_id is not None:
            query = query.where(SiteAgentRun.site_id == site_id)
        if scope.agent:
            query = query.where(SiteAgentRun.agent_key.in_(scope.agent))
        if scope.desk:
            query = query.where(
                SiteAgentRun.agent_key.in_(
                    select(AgentDefinition.key).where(AgentDefinition.desk.in_(scope.desk))
                )
            )
        if scope.created_after is not None:
            query = query.where(SiteAgentRun.created_at >= scope.created_after)
        if scope.created_before is not None:
            query = query.where(SiteAgentRun.created_at < scope.created_before)
        return query

    async def page(
        self,
        db: AsyncSession,
        site_id: str | None,
        statuses: list[str] | None,
        limit: int,
        offset: int,
        scope: RunScope | None = None,
    ) -> tuple[list[RunRecord], int]:
        query = self._scoped(select(SiteAgentRun), site_id, scope or RunScope())
        if statuses:
            query = query.where(SiteAgentRun.status.in_(statuses))
        total = await db.scalar(select(func.count()).select_from(query.subquery()))
        rows = await db.scalars(query.order_by(SiteAgentRun.seq.desc()).limit(limit).offset(offset))
        return [RunRecord.model_validate(r) for r in rows], int(total or 0)

    async def count_by_status(
        self, db: AsyncSession, site_id: str, scope: RunScope
    ) -> dict[str, int]:
        query = self._scoped(
            select(SiteAgentRun.status, func.count()).group_by(SiteAgentRun.status),
            site_id,
            scope,
        )
        return {status: int(n) for status, n in await db.execute(query)}

    async def latest_by_agent(self, db: AsyncSession, site_id: str) -> dict[str, RunRecord]:
        rows = await db.scalars(
            select(SiteAgentRun)
            .distinct(SiteAgentRun.agent_key)
            .where(SiteAgentRun.site_id == site_id)
            .order_by(SiteAgentRun.agent_key, SiteAgentRun.seq.desc())
        )
        return {r.agent_key: RunRecord.model_validate(r) for r in rows}

    async def latest_all(
        self, db: AsyncSession, site_ids: list[str] | None = None
    ) -> dict[tuple[str, str], RunRecord]:
        query = (
            select(SiteAgentRun)
            .distinct(SiteAgentRun.site_id, SiteAgentRun.agent_key)
            .order_by(SiteAgentRun.site_id, SiteAgentRun.agent_key, SiteAgentRun.seq.desc())
        )
        if site_ids is not None:
            query = query.where(SiteAgentRun.site_id.in_(site_ids))
        rows = await db.scalars(query)
        return {(r.site_id, r.agent_key): RunRecord.model_validate(r) for r in rows}

    async def last_done(
        self, db: AsyncSession, site_id: str, agent_key: str, before_seq_of: str
    ) -> RunRecord | None:
        current = select(SiteAgentRun.seq).where(SiteAgentRun.id == before_seq_of)
        row = await db.scalar(
            select(SiteAgentRun)
            .where(
                SiteAgentRun.site_id == site_id,
                SiteAgentRun.agent_key == agent_key,
                SiteAgentRun.status == "done",
                SiteAgentRun.seq < current.scalar_subquery(),
            )
            .order_by(SiteAgentRun.seq.desc())
            .limit(1)
        )
        return None if row is None else RunRecord.model_validate(row)

    async def claim_next(self, db: AsyncSession, per_site: int) -> RunOwned | None:
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(CLAIM_LOCK, 0))))
        run_id = await db.scalar(text(FAIR_CLAIM), {"per_site": per_site})
        if run_id is None:
            return None
        row = await db.get(SiteAgentRun, run_id)
        assert row is not None
        now = datetime.now(UTC)
        row.status = "running"
        row.started_at = now
        row.heartbeat_at = now
        row.updated_at = now
        await db.flush()
        return RunOwned.model_validate(row)

    async def update(self, db: AsyncSession, run_id: str, changes: RunChanges) -> RunRecord | None:
        values = changes.model_dump(exclude_none=True)
        values["updated_at"] = datetime.now(UTC)
        stmt = (
            update(SiteAgentRun)
            .where(SiteAgentRun.id == run_id)
            .values(**values)
            .returning(SiteAgentRun)
        )
        row = (await db.execute(stmt)).scalars().first()
        return None if row is None else RunRecord.model_validate(row)

    async def finish(self, db: AsyncSession, run_id: str, changes: RunChanges) -> None:
        values = changes.model_dump(exclude_none=True)
        values["updated_at"] = datetime.now(UTC)
        await db.execute(
            update(SiteAgentRun)
            .where(SiteAgentRun.id == run_id, SiteAgentRun.status == "running")
            .values(**values)
        )

    async def stop(
        self, db: AsyncSession, site_id: str | None, run_id: str, error: str
    ) -> RunRecord | None:
        now = datetime.now(UTC)
        stmt = update(SiteAgentRun).where(
            SiteAgentRun.id == run_id, SiteAgentRun.status.in_(("queued", "running", "waiting"))
        )
        if site_id is not None:
            stmt = stmt.where(SiteAgentRun.site_id == site_id)
        stmt = stmt.values(
            status="stopped", error=error, finished_at=now, updated_at=now
        ).returning(SiteAgentRun)
        row = (await db.execute(stmt)).scalars().first()
        return None if row is None else RunRecord.model_validate(row)

    async def requeue_running(self, db: AsyncSession) -> list[str]:
        stmt = (
            update(SiteAgentRun)
            .where(SiteAgentRun.status == "running")
            .values(
                status="queued",
                started_at=None,
                heartbeat_at=None,
                step=None,
                updated_at=datetime.now(UTC),
            )
            .returning(SiteAgentRun.id)
        )
        return list((await db.execute(stmt)).scalars().all())

    async def status_of(self, db: AsyncSession, run_id: str) -> str | None:
        return await db.scalar(select(SiteAgentRun.status).where(SiteAgentRun.id == run_id))

    async def waiting_on(self, db: AsyncSession, site_id: str, agent_key: str) -> RunRecord | None:
        row = await db.scalar(
            select(SiteAgentRun).where(
                SiteAgentRun.site_id == site_id,
                SiteAgentRun.agent_key == agent_key,
                SiteAgentRun.status == WAITING,
            )
        )
        return None if row is None else RunRecord.model_validate(row)

    async def requeue_waiting(
        self, db: AsyncSession, run_id: str, version: int
    ) -> RunRecord | None:
        now = datetime.now(UTC)
        stmt = (
            update(SiteAgentRun)
            .where(SiteAgentRun.id == run_id, SiteAgentRun.status == WAITING)
            .values(
                status=QUEUED,
                seq=literal_column("DEFAULT"),
                definition_version=version,
                skip_reason=None,
                summary=None,
                step=None,
                error=None,
                started_at=None,
                finished_at=None,
                heartbeat_at=None,
                created_at=now,
                updated_at=now,
            )
            .returning(SiteAgentRun)
        )
        row = (await db.execute(stmt)).scalars().first()
        return None if row is None else RunRecord.model_validate(row)

    async def fail_stalled(self, db: AsyncSession, cutoff: datetime, error: str) -> int:
        now = datetime.now(UTC)
        stmt = (
            update(SiteAgentRun)
            .where(
                SiteAgentRun.status == "running",
                text("coalesce(heartbeat_at, started_at, created_at) < :cutoff").bindparams(
                    cutoff=cutoff
                ),
            )
            .values(status="failed", error=error, finished_at=now, updated_at=now)
            .returning(SiteAgentRun.id)
        )
        return len((await db.execute(stmt)).scalars().all())


class SiteAgentRunEventRepository:
    async def last_seq(self, db: AsyncSession, run_id: str) -> int:
        found = await db.scalar(
            select(func.max(SiteAgentRunEvent.seq)).where(SiteAgentRunEvent.run_id == run_id)
        )
        return int(found or 0)

    async def add_many(
        self, db: AsyncSession, run_id: str, first_seq: int, events: list[RunEventDraft]
    ) -> int:
        if not events:
            return 0
        now = datetime.now(UTC)
        await db.execute(
            insert(SiteAgentRunEvent),
            [
                {
                    "run_id": run_id,
                    "seq": first_seq + i,
                    "kind": e.kind,
                    "data": e.data,
                    "created_at": now,
                }
                for i, e in enumerate(events)
            ],
        )
        return len(events)

    async def after(
        self, db: AsyncSession, run_id: str, after_seq: int, limit: int
    ) -> list[RunEvent]:
        rows = await db.scalars(
            select(SiteAgentRunEvent)
            .where(SiteAgentRunEvent.run_id == run_id, SiteAgentRunEvent.seq > after_seq)
            .order_by(SiteAgentRunEvent.seq.asc())
            .limit(limit)
        )
        return [RunEvent.model_validate(r) for r in rows]

    async def delete_for_runs(self, db: AsyncSession, run_ids: list[str]) -> None:
        if run_ids:
            await db.execute(delete(SiteAgentRunEvent).where(SiteAgentRunEvent.run_id.in_(run_ids)))

    async def delete_before(self, db: AsyncSession, cutoff: datetime) -> int:
        result = await db.execute(
            delete(SiteAgentRunEvent).where(SiteAgentRunEvent.created_at < cutoff)
        )
        return int(result.rowcount or 0)


agent_definitions = AgentDefinitionRepository()
site_desks = SiteDeskRepository()
site_agent_runs = SiteAgentRunRepository()
site_agent_run_events = SiteAgentRunEventRepository()
