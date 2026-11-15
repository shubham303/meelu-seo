from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.subscription.plans import FREE_PLAN, Plan, plan
from src.subscription.repository import account_subscriptions
from src.subscription.schemas import SubscriptionRecord

GRANTING = ("active", "past_due")
CANCELLED = "cancelled"


def live(record: SubscriptionRecord | None, now: datetime | None = None) -> bool:
    if record is None:
        return False
    now = now or datetime.now(UTC)
    if record.status in GRANTING:
        return True
    return (
        record.status == CANCELLED
        and record.current_period_end is not None
        and record.current_period_end > now
    )


def plan_of(record: SubscriptionRecord | None) -> Plan:
    return plan(record.plan) if record is not None and live(record) else FREE_PLAN


async def account_plan(db: AsyncSession, user_id: str) -> Plan:
    return plan_of(await account_subscriptions.get(db, user_id))


async def plans_by_user(db: AsyncSession, user_ids: list[str]) -> dict[str, Plan]:
    records = {r.user_id: r for r in await account_subscriptions.many(db, user_ids)}
    return {user_id: plan_of(records.get(user_id)) for user_id in user_ids}


async def background_ai_users(db: AsyncSession) -> list[str]:
    return [
        r.user_id
        for r in await account_subscriptions.with_paid_plan(db)
        if plan_of(r).background_ai
    ]


async def account_desks(db: AsyncSession, user_id: str) -> list[str]:
    return list((await account_plan(db, user_id)).desks)


async def has_desk(db: AsyncSession, user_id: str, desk: str) -> bool:
    return desk in (await account_plan(db, user_id)).desks
