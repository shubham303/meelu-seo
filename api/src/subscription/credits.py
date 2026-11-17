import calendar
import math
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import get_logger
from src.llm.repositories.calls import llm_calls
from src.providers.repository import provider_calls
from src.settings import settings
from src.subscription.access import ai_refusal, live, plan_of
from src.subscription.plans import FREE_PLAN, MICROS_PER_CREDIT, Plan
from src.subscription.repository import account_subscriptions, credit_grants
from src.subscription.schemas import CreditsView, SubscriptionRecord

log = get_logger()

MONTHLY = "monthly"
UPGRADE = "upgrade"
PACK = "pack"
ADMIN = "admin"
TRIAL = "trial"


def add_months(at: datetime, months: int) -> datetime:
    index = at.month - 1 + months
    year, month = at.year + index // 12, index % 12 + 1
    return at.replace(year=year, month=month, day=min(at.day, calendar.monthrange(year, month)[1]))


def usage_window(
    record: SubscriptionRecord | None, now: datetime | None = None
) -> tuple[datetime, datetime]:
    now = now or datetime.now(UTC)
    if live(record, now) and record is not None and record.current_period_start is not None:
        anchor = record.current_period_start
        months = (now.year - anchor.year) * 12 + now.month - anchor.month
        if add_months(anchor, months) > now:
            months -= 1
        return add_months(anchor, months), add_months(anchor, months + 1)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return start, add_months(start, 1)


def month_starts(after: datetime, before: datetime) -> list[datetime]:
    month = after.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if month < after:
        month = add_months(month, 1)
    starts: list[datetime] = []
    while month < before:
        starts.append(month)
        month = add_months(month, 1)
    return starts


def monthly_periods(
    record: SubscriptionRecord | None, last: datetime | None, now: datetime | None = None
) -> list[tuple[datetime, Plan]]:
    now = now or datetime.now(UTC)
    current = plan_of(record)
    start, _ = usage_window(record, now)
    if last is None or last >= start:
        return [(start, current)]
    anchored = live(record, now) and record is not None and record.current_period_start
    anchor = record.current_period_start if anchored and record is not None else start
    assert anchor is not None
    periods = [(month, FREE_PLAN) for month in month_starts(add_months(last, 1), anchor)]
    months = 0
    while (period := add_months(anchor, months)) < start:
        if period > last:
            periods.append((period, current))
        months += 1
    periods.append((start, current))
    return periods


def month_left(start: datetime, end: datetime, now: datetime) -> float:
    if end <= start:
        return 1.0
    return min(max((end - now) / (end - start), 0.0), 1.0)


def grant_day(at: datetime) -> str:
    return f"{at:%B} {at.day}"


def no_credits_message(next_grant_at: datetime) -> str:
    return (
        f"You have no credits left. Your plan adds more on {grant_day(next_grant_at)}. "
        "Upgrade or buy more credits."
    )


def whole(micros: int) -> int:
    return max(math.floor(micros / MICROS_PER_CREDIT), 0)


def spend(plan_micros: int, extra_micros: int, usage_micros: int) -> tuple[int, int]:
    from_plan = min(max(plan_micros, 0), max(usage_micros, 0))
    return plan_micros - from_plan, extra_micros - (usage_micros - from_plan)


def monthly_ref(start: datetime) -> str:
    return f"{MONTHLY}:{start.isoformat()}"


@dataclass(frozen=True)
class Balance:
    plan: Plan
    plan_micros: int
    extra_micros: int
    starts_at: datetime
    next_grant_at: datetime

    @property
    def total_micros(self) -> int:
        return self.plan_micros + self.extra_micros

    @property
    def empty(self) -> bool:
        return self.total_micros <= 0

    @property
    def message(self) -> str:
        return no_credits_message(self.next_grant_at)


async def total_usage(db: AsyncSession, user_id: str, since: datetime | None = None) -> int:
    return await llm_calls.cost(db, user_id, since) + await provider_calls.cost(db, user_id, since)


async def _settle(db: AsyncSession, user_id: str) -> SubscriptionRecord:
    locked = await account_subscriptions.get_for_update(db, user_id)
    assert locked is not None
    used = await total_usage(db, user_id)
    plan_micros, extra_micros = spend(
        locked.plan_credits_micros, locked.extra_credits_micros, used - locked.settled_usage_micros
    )
    await account_subscriptions.update(
        db,
        user_id,
        {
            "plan_credits_micros": plan_micros,
            "extra_credits_micros": extra_micros,
            "settled_usage_micros": used,
        },
    )
    return locked.model_copy(
        update={
            "plan_credits_micros": plan_micros,
            "extra_credits_micros": extra_micros,
            "settled_usage_micros": used,
        }
    )


async def grant_plan_credits(
    db: AsyncSession,
    user_id: str,
    kind: str,
    ref: str,
    credits: int,
    current: Plan,
    period_start: datetime,
) -> int | None:
    if credits <= 0:
        return None
    await account_subscriptions.ensure(db, user_id)
    if await credit_grants.exists(db, user_id, ref):
        return None
    settled = await _settle(db, user_id)
    if await credit_grants.exists(db, user_id, ref):
        return None
    cap = current.rollover_credits * MICROS_PER_CREDIT
    room = max(cap - settled.plan_credits_micros, 0)
    added = max(min(credits, room // MICROS_PER_CREDIT), 0)
    if not await credit_grants.insert(
        db,
        user_id,
        {
            "kind": kind,
            "ref": ref,
            "credits": added,
            "capped_credits": max(credits, 0) - added,
            "plan": current.key,
            "period_start": period_start,
        },
    ):
        return None
    await account_subscriptions.update(
        db,
        user_id,
        {"plan_credits_micros": settled.plan_credits_micros + added * MICROS_PER_CREDIT},
    )
    if added < credits:
        log.info(
            "credits.grant_capped",
            user_id=user_id,
            kind=kind,
            plan=current.key,
            period_start=period_start.isoformat(),
            granted=added,
            not_added=credits - added,
        )
    return added


async def grant_extra_credits(
    db: AsyncSession, user_id: str, kind: str, ref: str, credits: int, note: str | None
) -> bool:
    await account_subscriptions.ensure(db, user_id)
    settled = await _settle(db, user_id)
    if not await credit_grants.insert(
        db,
        user_id,
        {"kind": kind, "ref": ref, "credits": credits, "capped_credits": 0, "note": note},
    ):
        return False
    await account_subscriptions.update(
        db,
        user_id,
        {"extra_credits_micros": settled.extra_credits_micros + credits * MICROS_PER_CREDIT},
    )
    return True


async def ensure_trial(db: AsyncSession, user_id: str) -> None:
    record = await account_subscriptions.ensure(db, user_id)
    if live(record) or settings.plan_free_trial_credits <= 0:
        return
    if await credit_grants.exists(db, user_id, TRIAL):
        return
    await grant_extra_credits(
        db, user_id, TRIAL, TRIAL, settings.plan_free_trial_credits, "One-time free credits"
    )


async def ensure_monthly(db: AsyncSession, user_id: str) -> SubscriptionRecord:
    await ensure_trial(db, user_id)
    record = await account_subscriptions.ensure(db, user_id)
    last = await credit_grants.latest_period_start(db, user_id, MONTHLY)
    granted = False
    for period_start, period_plan in monthly_periods(record, last):
        if period_plan.monthly_credits <= 0:
            continue
        ref = monthly_ref(period_start)
        if await credit_grants.exists(db, user_id, ref):
            continue
        await grant_plan_credits(
            db, user_id, MONTHLY, ref, period_plan.monthly_credits, period_plan, period_start
        )
        granted = True
    if not granted:
        return record
    found = await account_subscriptions.get(db, user_id)
    assert found is not None
    return found


async def balance(db: AsyncSession, user_id: str) -> Balance:
    record = await ensure_monthly(db, user_id)
    start, end = usage_window(record)
    unsettled = await total_usage(db, user_id) - record.settled_usage_micros
    plan_micros, extra_micros = spend(
        record.plan_credits_micros, record.extra_credits_micros, unsettled
    )
    return Balance(
        plan=plan_of(record),
        plan_micros=plan_micros,
        extra_micros=extra_micros,
        starts_at=start,
        next_grant_at=end,
    )


async def refusal(db: AsyncSession, user_id: str) -> str | None:
    current = await balance(db, user_id)
    return ai_refusal(current.plan) or (current.message if current.empty else None)


async def view(db: AsyncSession, user_id: str) -> CreditsView:
    current = await balance(db, user_id)
    return CreditsView(
        balance=whole(current.total_micros),
        plan_credits=whole(current.plan_micros),
        extra_credits=whole(current.extra_micros),
        monthly_grant=current.plan.monthly_credits,
        granted_this_month=await credit_grants.plan_credits_for_period(
            db, user_id, current.starts_at
        ),
        used_this_month=math.ceil(
            await total_usage(db, user_id, current.starts_at) / MICROS_PER_CREDIT
        ),
        rollover_months=settings.plan_rollover_months,
        rollover_cap=current.plan.rollover_credits,
        next_grant_at=current.next_grant_at,
        empty=current.empty,
    )
