from collections import defaultdict
from collections.abc import Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import CREDITS, PLAN, SUBSCRIPTION
from src.agent_schedule.repository import agent_definitions, site_agent_runs, site_desks
from src.agent_schedule.rules import in_plan
from src.agent_schedule.schemas import DefinitionRecord, RunChanges, RunRecord
from src.agent_schedule.waiting.inputs import present_inputs
from src.agent_schedule.waiting.reasons import waiting_input, wanted
from src.core.logging import get_logger
from src.sites.repository import sites
from src.sites.schemas import SiteRef
from src.subscription import credits
from src.subscription.access import plans_by_user
from src.subscription.plans import Plan

log = get_logger()

Pair = tuple[str, str]


def account_inputs(definition: DefinitionRecord, plan: Plan, funded: bool) -> set[str]:
    return {
        *([PLAN] if in_plan(definition, plan) else []),
        *([CREDITS] if funded else []),
    }


class WaitingService:
    async def ready_pairs(
        self,
        db: AsyncSession,
        refs: list[SiteRef],
        definitions: list[DefinitionRecord],
        latest: dict[Pair, RunRecord],
        owners: dict[str, Plan],
        inputs: set[str] | None = None,
    ) -> set[Pair]:
        owner_of = {site.id: site.user_id for site in refs}
        waiting: dict[Pair, tuple[DefinitionRecord, frozenset[str]]] = {}
        for site in refs:
            for definition in definitions:
                last = latest.get((site.id, definition.key))
                awaited = waiting_input(last)
                if (
                    last is None
                    or awaited is None
                    or (inputs is not None and awaited not in inputs)
                ):
                    continue
                waiting[(site.id, definition.key)] = (
                    definition,
                    wanted(definition.needs, last.skip_reason or ""),
                )
        if not waiting:
            return set()
        site_wants: dict[str, set[str]] = defaultdict(set)
        for (site_id, _), (_, wants) in waiting.items():
            site_wants[site_id] |= wants
        present = await present_inputs(db, site_wants)
        funded = await self._funded(
            db, {owner_of[site_id] for (site_id, _), (_, w) in waiting.items() if CREDITS in w}
        )
        return {
            (site_id, key)
            for (site_id, key), (definition, wants) in waiting.items()
            if wants
            <= present[site_id]
            | account_inputs(definition, owners[owner_of[site_id]], owner_of[site_id] in funded)
        }

    async def wake_waiting(
        self, db: AsyncSession, user_id: str, site_id: str | None, inputs: Iterable[str]
    ) -> int:
        try:
            async with db.begin_nested():
                return await self._wake(db, user_id, site_id, set(inputs))
        except Exception as exc:
            log.error("agent_schedule.wake_failed", site_id=site_id, error=str(exc))
            return 0

    async def _wake(
        self, db: AsyncSession, user_id: str, site_id: str | None, inputs: set[str]
    ) -> int:
        refs = await sites.list_refs(
            db, ids=None if site_id is None else [site_id], user_id=user_id
        )
        site_ids = [site.id for site in refs]
        latest = await site_agent_runs.latest_all(db, site_ids) if site_ids else {}
        if not any(waiting_input(run) in inputs for run in latest.values()):
            return 0
        definitions = [d for d in await agent_definitions.all(db) if d.enabled]
        owners = await plans_by_user(db, [user_id])
        ready = await self.ready_pairs(db, refs, definitions, latest, owners, inputs)
        if not ready:
            return 0
        desks_off = await site_desks.disabled_pairs(db, site_ids)
        queued = await self.release(db, refs, definitions, latest, owners, desks_off, ready)
        if queued:
            log.info("agent_schedule.woken", site_id=site_id, inputs=sorted(inputs), queued=queued)
        return queued

    async def release(
        self,
        db: AsyncSession,
        refs: list[SiteRef],
        definitions: list[DefinitionRecord],
        latest: dict[Pair, RunRecord],
        owners: dict[str, Plan],
        desks_off: set[Pair],
        ready: set[Pair],
    ) -> int:
        queued = 0
        for site in refs:
            for definition in definitions:
                pair = (site.id, definition.key)
                run = latest.get(pair)
                if (
                    run is None
                    or pair not in ready
                    or not definition.enabled
                    or (site.id, definition.desk) in desks_off
                ):
                    continue
                if not in_plan(definition, owners[site.user_id]):
                    if run.skip_reason != SUBSCRIPTION:
                        await site_agent_runs.update(
                            db, run.id, RunChanges(skip_reason=SUBSCRIPTION)
                        )
                    continue
                woken = await site_agent_runs.requeue_waiting(db, run.id, definition.version)
                queued += int(woken is not None)
        return queued

    async def _funded(self, db: AsyncSession, user_ids: set[str]) -> set[str]:
        return {user_id for user_id in user_ids if await credits.refusal(db, user_id) is None}


waiting_service = WaitingService()
