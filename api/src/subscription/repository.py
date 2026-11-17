from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.subscription.models.account_subscription import AccountSubscription
from src.subscription.models.credit_grant import CreditGrant
from src.subscription.schemas import CreditGrantRecord, SubscriptionRecord


class AccountSubscriptionRepository:
    async def ensure(self, db: AsyncSession, user_id: str) -> SubscriptionRecord:
        await db.execute(
            insert(AccountSubscription)
            .values(user_id=user_id)
            .on_conflict_do_nothing(index_elements=["user_id"])
        )
        found = await self.get(db, user_id)
        assert found is not None
        return found

    async def get(self, db: AsyncSession, user_id: str) -> SubscriptionRecord | None:
        row = await db.get(AccountSubscription, user_id, populate_existing=True)
        return None if row is None else SubscriptionRecord.model_validate(row)

    async def get_for_update(self, db: AsyncSession, user_id: str) -> SubscriptionRecord | None:
        result = await db.execute(
            select(AccountSubscription)
            .where(AccountSubscription.user_id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return None if row is None else SubscriptionRecord.model_validate(row)

    async def find_by_dodo_id(
        self, db: AsyncSession, dodo_subscription_id: str
    ) -> SubscriptionRecord | None:
        result = await db.execute(
            select(AccountSubscription).where(
                AccountSubscription.dodo_subscription_id == dodo_subscription_id
            )
        )
        row = result.scalar_one_or_none()
        return None if row is None else SubscriptionRecord.model_validate(row)

    async def update(self, db: AsyncSession, user_id: str, values: dict[str, Any]) -> None:
        await db.execute(
            update(AccountSubscription)
            .where(AccountSubscription.user_id == user_id)
            .values(**values, updated_at=datetime.now(UTC))
        )

    async def with_paid_plan_or_credits(self, db: AsyncSession) -> list[SubscriptionRecord]:
        result = await db.execute(
            select(AccountSubscription).where(
                or_(
                    AccountSubscription.plan != "free",
                    AccountSubscription.plan_credits_micros
                    + AccountSubscription.extra_credits_micros
                    > 0,
                )
            )
        )
        return [SubscriptionRecord.model_validate(r) for r in result.scalars()]

    async def many(self, db: AsyncSession, user_ids: list[str]) -> list[SubscriptionRecord]:
        if not user_ids:
            return []
        result = await db.execute(
            select(AccountSubscription).where(AccountSubscription.user_id.in_(user_ids))
        )
        return [SubscriptionRecord.model_validate(r) for r in result.scalars()]


class CreditGrantRepository:
    async def exists(self, db: AsyncSession, user_id: str, ref: str) -> bool:
        result = await db.execute(
            select(CreditGrant.id).where(CreditGrant.user_id == user_id, CreditGrant.ref == ref)
        )
        return result.first() is not None

    async def insert(self, db: AsyncSession, user_id: str, values: dict[str, Any]) -> bool:
        now = datetime.now(UTC)
        result = await db.execute(
            insert(CreditGrant)
            .values(id=uid("cgrant"), user_id=user_id, created_at=now, updated_at=now, **values)
            .on_conflict_do_nothing(constraint="credit_grants_user_ref_key")
            .returning(CreditGrant.id)
        )
        return result.first() is not None

    async def latest_period_start(
        self, db: AsyncSession, user_id: str, kind: str
    ) -> datetime | None:
        result = await db.execute(
            select(func.max(CreditGrant.period_start)).where(
                CreditGrant.user_id == user_id, CreditGrant.kind == kind
            )
        )
        return result.scalar_one()

    async def plan_credits_for_period(
        self, db: AsyncSession, user_id: str, period_start: datetime
    ) -> int:
        result = await db.execute(
            select(func.coalesce(func.sum(CreditGrant.credits), 0)).where(
                CreditGrant.user_id == user_id,
                CreditGrant.period_start == period_start,
                CreditGrant.kind.in_(("monthly", "upgrade")),
            )
        )
        return int(result.scalar_one())

    async def page(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[CreditGrantRecord]:
        query = (
            select(CreditGrant)
            .where(CreditGrant.user_id == user_id)
            .order_by(CreditGrant.seq.desc())
        )
        return await PaginationService.paginate_query(
            db, query, paging.page, paging.page_size, CreditGrantRecord
        )


account_subscriptions = AccountSubscriptionRepository()
credit_grants = CreditGrantRepository()
