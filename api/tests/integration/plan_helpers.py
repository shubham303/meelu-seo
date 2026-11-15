from src.core.database import unit_of_work
from src.subscription import credits
from src.subscription.plans import MICROS_PER_CREDIT
from src.subscription.repository import account_subscriptions


async def user_id_of(client) -> str:
    r = await client.get("/api/auth/me")
    assert r.status_code == 200, r.text
    return r.json()["data"]["id"]


async def set_balance(user_id: str, plan_credits: float, extra_credits: float = 0) -> None:
    async with unit_of_work() as db:
        await credits.ensure_monthly(db, user_id)
        await account_subscriptions.update(
            db,
            user_id,
            {
                "plan_credits_micros": round(plan_credits * MICROS_PER_CREDIT),
                "extra_credits_micros": round(extra_credits * MICROS_PER_CREDIT),
                "settled_usage_micros": await credits.total_usage(db, user_id),
            },
        )


async def used_micros(client) -> int:
    user_id = await user_id_of(client)
    async with unit_of_work() as db:
        return await credits.total_usage(db, user_id)
