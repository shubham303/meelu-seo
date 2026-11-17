from dataclasses import replace
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.subscription.plans import ALL_DESKS, FREE_PLAN, Plan, plan
from src.subscription.repository import account_subscriptions
from src.subscription.schemas import SubscriptionRecord

GRANTING = ("active", "past_due")
CANCELLED = "cancelled"
WRITER_DESK = "content"
AI_UPGRADE = (
    "Chat, AI writing and SEO data are part of the paid plans. Upgrade to use them with Meelu."
)
WRITER_UPGRADE = (
    "Writing with Meelu is part of the paid plans. "
    "Upgrade to let Meelu write and edit pages for you."
)


def ai_refusal(current: Plan, desk: str | None = None) -> str | None:
    if current.ai:
        return None
    return WRITER_UPGRADE if desk == WRITER_DESK else AI_UPGRADE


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


def has_credits(record: SubscriptionRecord) -> bool:
    return record.plan_credits_micros + record.extra_credits_micros > 0


def plan_of(record: SubscriptionRecord | None) -> Plan:
    if record is not None and live(record):
        return plan(record.plan)
    if record is not None and has_credits(record):
        return replace(FREE_PLAN, desks=ALL_DESKS, background_ai=True, ai=True)
    return FREE_PLAN


async def account_plan(db: AsyncSession, user_id: str) -> Plan:
    return plan_of(await account_subscriptions.get(db, user_id))


async def plans_by_user(db: AsyncSession, user_ids: list[str]) -> dict[str, Plan]:
    records = {r.user_id: r for r in await account_subscriptions.many(db, user_ids)}
    return {user_id: plan_of(records.get(user_id)) for user_id in user_ids}


async def background_ai_users(db: AsyncSession) -> list[str]:
    return [
        r.user_id
        for r in await account_subscriptions.with_paid_plan_or_credits(db)
        if plan_of(r).background_ai
    ]
