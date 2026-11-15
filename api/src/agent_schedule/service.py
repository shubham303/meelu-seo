from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import CHECKS, CheckContext, connections
from src.agent_schedule.constants import (
    ACTIVE_STATUSES,
    DESKS,
    EVENT_CHARS,
    NO_CREDITS,
    STALE_RUN_MINUTES,
    SUBSCRIPTION,
)
from src.agent_schedule.definitions import SEED
from src.agent_schedule.repository import (
    agent_definitions,
    site_agent_run_events,
    site_agent_runs,
    site_desks,
)
from src.agent_schedule.schemas import (
    DefinitionRecord,
    DeskAgent,
    DeskResponse,
    LastRun,
    OffsetPagination,
    RunChanges,
    RunEventDraft,
    RunEventsPage,
    RunFilters,
    RunOwned,
    RunPage,
    RunRecord,
    RunScope,
    RunSummary,
)
from src.core.logging import get_logger
from src.providers.errors import NoCreditsError
from src.settings import settings
from src.sites.repository import sites
from src.subscription import credits
from src.subscription.access import account_plan, plans_by_user
from src.subscription.plans import Plan

log = get_logger()


@dataclass(frozen=True)
class RunPlan:
    run: RunOwned
    definition: DefinitionRecord | None = None
    context: str = ""
    finished: RunChanges | None = None
    limited_writes: dict[str, tuple[str, frozenset[str]]] = field(default_factory=dict)


def due(
    every_days: int,
    last: RunRecord | None,
    now: datetime,
    crawled_at: datetime | None = None,
) -> bool:
    if last is None:
        return True
    if last.status in ACTIVE_STATUSES:
        return False
    finished = last.finished_at or last.created_at
    if crawled_at is not None and crawled_at > finished:
        return True
    return now - finished >= timedelta(days=every_days)


def uses_model(definition: DefinitionRecord) -> bool:
    return bool(definition.prompt.strip())


def in_plan(definition: DefinitionRecord, plan: Plan) -> bool:
    if not uses_model(definition):
        return True
    return plan.background_ai and definition.desk in plan.desks


def plan_refusal(definition: DefinitionRecord) -> str:
    return f"{definition.name} is not part of your plan. Upgrade in Settings to run it."


def should_queue(
    definition: DefinitionRecord,
    desk_enabled: bool,
    owner_plan: Plan,
    last: RunRecord | None,
    now: datetime,
    crawled_at: datetime | None,
) -> bool:
    return (
        definition.enabled
        and desk_enabled
        and in_plan(definition, owner_plan)
        and due(
            definition.every_days,
            last,
            now,
            None if uses_model(definition) else crawled_at,
        )
    )


def missing_needs(needs: list[str], connected: set[str]) -> list[str]:
    return [n for n in needs if n not in connected]


def needs_reason(missing: list[str]) -> str:
    return f"needs_{missing[0]}"


def ended(status: str, **fields) -> RunChanges:
    return RunChanges(status=status, finished_at=datetime.now(UTC), **fields)


def clipped(value: Any) -> Any:
    if isinstance(value, str):
        return value if len(value) <= EVENT_CHARS else value[: EVENT_CHARS - 1] + "…"
    if isinstance(value, dict):
        return {k: clipped(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clipped(v) for v in value]
    return value


class AgentScheduleService:
    def __init__(self) -> None:
        self._seeded = False

    async def ensure_seeded(self, db: AsyncSession) -> int:
        if self._seeded:
            return 0
        synced = await agent_definitions.upsert_seed(db, [d.values() for d in SEED])
        self._seeded = True
        log.info("agent_schedule.seeded", synced=synced)
        return synced

    async def definitions(self, db: AsyncSession) -> list[DefinitionRecord]:
        await self.ensure_seeded(db)
        return await agent_definitions.all(db)

    async def definition(self, db: AsyncSession, key: str) -> DefinitionRecord:
        await self.ensure_seeded(db)
        found = await agent_definitions.get(db, key)
        if found is None:
            raise HTTPException(404, f"No agent {key}.")
        return found

    async def list_desks(self, db: AsyncSession, site_id: str) -> list[DeskResponse]:
        definitions = [d for d in await self.definitions(db) if d.enabled]
        enabled = {d.desk: d.enabled for d in await site_desks.for_site(db, site_id)}
        latest = await site_agent_runs.latest_by_agent(db, site_id)
        connected = await connections(db, site_id)
        return [
            DeskResponse(
                desk=desk,
                enabled=enabled.get(desk, True),
                agents=[
                    DeskAgent(
                        key=d.key,
                        name=d.name,
                        job=d.job,
                        every_days=d.every_days,
                        needs=d.needs,
                        last_run=None
                        if d.key not in latest
                        else LastRun.model_validate(latest[d.key], from_attributes=True),
                        missing=missing_needs(d.needs, connected),
                    )
                    for d in definitions
                    if d.desk == desk
                ],
            )
            for desk in DESKS
        ]

    async def set_desk(
        self, db: AsyncSession, user_id: str, site_id: str, desk: str, enabled: bool
    ) -> DeskResponse:
        if desk not in DESKS:
            raise HTTPException(404, f"No desk {desk}. Desks: {', '.join(DESKS)}.")
        await site_desks.upsert(db, user_id, site_id, desk, enabled)
        return next(d for d in await self.list_desks(db, site_id) if d.desk == desk)

    async def set_desks(
        self, db: AsyncSession, user_id: str, site_id: str, desks: list[str]
    ) -> list[DeskResponse]:
        wanted = set(desks)
        for desk in DESKS:
            await site_desks.upsert(db, user_id, site_id, desk, desk in wanted)
        return await self.list_desks(db, site_id)

    async def list_runs(
        self, db: AsyncSession, site_id: str | None, filters: RunFilters
    ) -> RunPage:
        data, total = await site_agent_runs.page(
            db, site_id, filters.status, filters.limit, filters.offset, filters
        )
        return RunPage(
            data=data,
            pagination=OffsetPagination(
                total=total,
                limit=filters.limit,
                offset=filters.offset,
                has_next=filters.offset + len(data) < total,
            ),
        )

    async def summarize_runs(self, db: AsyncSession, site_id: str, scope: RunScope) -> RunSummary:
        counts = await site_agent_runs.count_by_status(db, site_id, scope)
        return RunSummary(
            total=sum(counts.values()),
            done=counts.get("done", 0),
            skipped=counts.get("skipped", 0),
            failed=counts.get("failed", 0),
            active=sum(counts.get(s, 0) for s in ACTIVE_STATUSES),
        )

    async def get_run(self, db: AsyncSession, site_id: str, run_id: str) -> RunRecord:
        run = await site_agent_runs.get_on_site(db, site_id, run_id)
        if run is None:
            raise HTTPException(404, f"No agent run {run_id} on this website.")
        return run

    async def run_events(
        self, db: AsyncSession, site_id: str, run_id: str, after_seq: int, limit: int
    ) -> RunEventsPage:
        run = await self.get_run(db, site_id, run_id)
        events = await site_agent_run_events.after(db, run_id, after_seq, limit + 1)
        return RunEventsPage(run=run, events=events[:limit], has_more=len(events) > limit)

    async def last_event_seq(self, db: AsyncSession, run_id: str) -> int:
        return await site_agent_run_events.last_seq(db, run_id)

    async def record_events(
        self,
        db: AsyncSession,
        run_id: str,
        first_seq: int,
        events: list[RunEventDraft],
        step: str | None = None,
    ) -> int:
        added = await site_agent_run_events.add_many(
            db,
            run_id,
            first_seq,
            [RunEventDraft(kind=e.kind, data=clipped(e.data)) for e in events],
        )
        if step:
            await site_agent_runs.update(db, run_id, RunChanges(step=step))
        return added

    async def prune_events(self, db: AsyncSession, now: datetime | None = None) -> int:
        cutoff = (now or datetime.now(UTC)) - timedelta(
            days=settings.meelu_agent_run_events_keep_days
        )
        return await site_agent_run_events.delete_before(db, cutoff)

    async def queue_run(
        self, db: AsyncSession, user_id: str, site_id: str, agent_key: str
    ) -> RunRecord:
        definition = await self.definition(db, agent_key)
        if not in_plan(definition, await account_plan(db, user_id)):
            raise HTTPException(402, plan_refusal(definition))
        if uses_model(definition):
            refused = await credits.refusal(db, user_id)
            if refused:
                raise NoCreditsError(refused)
        run = await site_agent_runs.create(db, user_id, site_id, agent_key, definition.version)
        if run is None:
            raise HTTPException(409, f"{definition.name} is already queued or running here.")
        return run

    async def plan_queue(self, db: AsyncSession, now: datetime | None = None) -> int:
        now = now or datetime.now(UTC)
        definitions = [d for d in await self.definitions(db) if d.enabled]
        if not definitions:
            return 0
        desks_off = await site_desks.disabled_pairs(db)
        latest = await site_agent_runs.latest_all(db)
        refs = await sites.list_refs(db)
        owners = await plans_by_user(db, list({site.user_id for site in refs}))
        queued = 0
        for site in refs:
            for definition in definitions:
                if not should_queue(
                    definition,
                    (site.id, definition.desk) not in desks_off,
                    owners[site.user_id],
                    latest.get((site.id, definition.key)),
                    now,
                    site.last_crawled_at,
                ):
                    continue
                created = await site_agent_runs.create(
                    db, site.user_id, site.id, definition.key, definition.version
                )
                queued += int(created is not None)
        return queued

    async def fail_stalled(self, db: AsyncSession) -> int:
        cutoff = datetime.now(UTC) - timedelta(minutes=STALE_RUN_MINUTES)
        return await site_agent_runs.fail_stalled(
            db, cutoff, "The run stopped reporting progress, so it was ended."
        )

    async def claim(self, db: AsyncSession) -> RunOwned | None:
        return await site_agent_runs.claim_next(db)

    async def heartbeat(self, db: AsyncSession, run_id: str) -> None:
        await site_agent_runs.update(db, run_id, RunChanges(heartbeat_at=datetime.now(UTC)))

    async def finish(self, db: AsyncSession, run_id: str, changes: RunChanges) -> None:
        await site_agent_runs.update(db, run_id, changes)

    async def prepare(self, db: AsyncSession, run: RunOwned) -> RunPlan:
        site = await sites.get(db, run.user_id, run.site_id)
        if site is None:
            return RunPlan(run=run, finished=ended("failed", error="The website is gone."))
        definition = await agent_definitions.get(db, run.agent_key)
        if definition is None:
            return RunPlan(run=run, finished=ended("failed", error="The agent is gone."))
        if not in_plan(definition, await account_plan(db, run.user_id)):
            return RunPlan(
                run=run,
                definition=definition,
                finished=ended("skipped", skip_reason=SUBSCRIPTION),
            )
        refused = uses_model(definition) and await credits.refusal(db, run.user_id)
        if refused:
            log.warning("agent_schedule.no_credits", user_id=run.user_id, agent=definition.key)
            return RunPlan(
                run=run,
                definition=definition,
                finished=ended("skipped", skip_reason=NO_CREDITS),
            )
        missing = missing_needs(definition.needs, await connections(db, site.id))
        if missing:
            return RunPlan(
                run=run,
                definition=definition,
                finished=ended("skipped", skip_reason=needs_reason(missing)),
            )
        check = CHECKS.get(definition.check)
        if check is None:
            return RunPlan(
                run=run,
                definition=definition,
                finished=ended("failed", error=f"Unknown check {definition.check}."),
            )
        previous = await site_agent_runs.last_done(db, site.id, definition.key, run.id)
        result = await check(
            db,
            CheckContext(
                user_id=run.user_id,
                site_id=site.id,
                domain=site.domain,
                since=previous.started_at if previous else None,
            ),
        )
        if not result.work:
            return RunPlan(
                run=run,
                definition=definition,
                finished=ended("skipped", skip_reason=result.reason),
            )
        if not uses_model(definition):
            return RunPlan(
                run=run,
                definition=definition,
                finished=ended("done", summary=result.summary or "Checked the site."),
            )
        return RunPlan(
            run=run,
            definition=definition,
            context=result.context,
            limited_writes=result.limited_writes,
        )


agent_schedule_service = AgentScheduleService()
