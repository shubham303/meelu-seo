from datetime import datetime, timedelta

from src.agent_schedule.constants import OPEN_STATUSES
from src.agent_schedule.schemas import DefinitionRecord, RunRecord
from src.subscription.plans import Plan


def due(
    every_days: int,
    last: RunRecord | None,
    now: datetime,
    crawled_at: datetime | None = None,
) -> bool:
    if last is None:
        return True
    if last.status in OPEN_STATUSES:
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
