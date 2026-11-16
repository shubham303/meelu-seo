from src.agent_schedule.constants import (
    COMPETITOR_BACKLINKS,
    CREDITS,
    DAILY_DATA,
    HISTORY,
    KEY_EVENTS,
    NEEDS,
    NO_COMPETITOR_BACKLINKS,
    NO_CREDITS,
    NO_DAILY_DATA,
    NO_PAGE_EMBEDDINGS,
    NO_PAGE_TYPES,
    NO_PAGES,
    NO_SIGNUP_EVENT,
    NO_SITE_PROFILE,
    NO_TRACKED_QUESTIONS,
    NOT_ENOUGH_HISTORY,
    PAGE_EMBEDDINGS,
    PAGE_TYPES,
    PAGES,
    PLAN,
    SITE_PROFILE,
    SKIPPED,
    SUBSCRIPTION,
    TRACKED_QUESTIONS,
    WAITING,
)
from src.agent_schedule.schemas import RunRecord

WAITS_FOR: dict[str, str] = {
    **{f"needs_{need}": need for need in NEEDS},
    NO_PAGES: PAGES,
    NO_PAGE_TYPES: PAGE_TYPES,
    NO_PAGE_EMBEDDINGS: PAGE_EMBEDDINGS,
    NO_SITE_PROFILE: SITE_PROFILE,
    NO_TRACKED_QUESTIONS: TRACKED_QUESTIONS,
    NO_SIGNUP_EVENT: KEY_EVENTS,
    NO_DAILY_DATA: DAILY_DATA,
    NOT_ENOUGH_HISTORY: HISTORY,
    NO_COMPETITOR_BACKLINKS: COMPETITOR_BACKLINKS,
    SUBSCRIPTION: PLAN,
    NO_CREDITS: CREDITS,
}


def waits_for(reason: str | None) -> str | None:
    return WAITS_FOR.get(reason) if reason else None


def waiting_input(run: RunRecord | None) -> str | None:
    if run is None or run.status != WAITING:
        return None
    return waits_for(run.skip_reason)


def held_status(reason: str | None) -> str:
    return WAITING if waits_for(reason) else SKIPPED


def wanted(needs: list[str], reason: str) -> frozenset[str]:
    return frozenset({*needs, WAITS_FOR[reason]})
