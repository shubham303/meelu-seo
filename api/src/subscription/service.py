import json
import math
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import ACCOUNT_INPUTS
from src.agent_schedule.waiting.service import waiting_service
from src.core.ids import uid
from src.core.logging import get_logger
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.schemas import parse_datetime
from src.crawl_jobs.schemas import CrawlJobCreateRequest
from src.crawl_jobs.service import crawl_job_service
from src.profile.repository import users
from src.settings import settings
from src.sites.repository import sites
from src.subscription import credits, dodo, pack_payments
from src.subscription.access import live, plan_of
from src.subscription.plans import (
    FREE,
    PLANS,
    PLANS_BY_KEY,
    Plan,
    is_upgrade,
    plan,
)
from src.subscription.repository import account_subscriptions, credit_grants
from src.subscription.schemas import (
    AccountPlan,
    ChangePreview,
    CheckoutResponse,
    CreditGrantRecord,
    CreditPackChoice,
    CreditPackOffer,
    CreditsView,
    CurrentPlan,
    DodoSubscription,
    PlanChoice,
    PlanOffer,
    PlanResponse,
    PortalResponse,
    SubscriptionRecord,
)

log = get_logger()

NONE = "none"
ACTIVE = "active"
OPEN_STATUSES = ("active", "past_due", "on_hold", "paused")
PLAN_CRAWL = "plan_started"
NOT_CONFIGURED = "Payments are not set up on this server yet."
SAVE_FAILED = "The change could not be saved. Try again."
PACKS_NOT_CONFIGURED = "Credit packs are not set up on this server yet."
PACKS_NEED_A_PLAN = (
    "Extra credits are for the paid plans. Pick a plan first, and then you can buy more credits."
)
PAYMENT_SUCCEEDED = "payment.succeeded"
PAYMENT_FAILED = (
    "The upgrade did not go through because the payment failed. Check your payment method "
    "and try again."
)


def remaining_fraction(record: SubscriptionRecord, now: datetime) -> float:
    start, end = record.current_period_start, record.current_period_end
    if start is None or end is None or end <= start:
        return 1.0
    return min(max((end - now) / (end - start), 0.0), 1.0)


class SubscriptionService:
    async def plan(self, db: AsyncSession, user_id: str) -> PlanResponse:
        account_credits = await credits.view(db, user_id)
        record = await account_subscriptions.get(db, user_id)
        current = plan_of(record)
        return PlanResponse(
            plans=[
                PlanOffer(
                    key=p.key,
                    name=p.name,
                    rank=p.rank,
                    monthly_cents=p.monthly_cents,
                    yearly_cents=p.yearly_cents,
                    max_sites=p.max_sites,
                    pages_per_site=p.pages_per_site,
                    monthly_credits=p.monthly_credits,
                    rollover_credits=p.rollover_credits,
                    desks=list(p.desks),
                )
                for p in PLANS
            ],
            current=self._current(record),
            credits=account_credits,
            credit_pack=CreditPackOffer(
                available=dodo.packs_configured() and current.ai,
                credits=settings.plan_credit_pack_credits,
                cents=settings.plan_credit_pack_cents,
            ),
            desks=list(current.desks),
            checkout_available=dodo.is_configured(),
            portal_available=bool(
                settings.dodo_payments_api_key and record and record.dodo_customer_id
            ),
            site_count=await sites.count(db, user_id),
            max_sites=current.max_sites,
            contact_email=settings.plan_contact_email,
        )

    def _current(self, record: SubscriptionRecord | None) -> CurrentPlan:
        if record is None or not live(record) or record.plan == FREE:
            return CurrentPlan(
                plan=FREE,
                period=None,
                status=record.status if record else NONE,
                current_period_end=None,
                cancel_at_period_end=False,
                scheduled_plan=None,
                scheduled_period=None,
                renewal_cents=None,
                billed=False,
            )
        renews_as = plan(record.scheduled_plan or record.plan)
        renews_period = record.scheduled_period or record.period or "monthly"
        return CurrentPlan(
            plan=record.plan,
            period=record.period,
            status=record.status,
            current_period_end=record.current_period_end,
            cancel_at_period_end=record.cancel_at_period_end,
            scheduled_plan=record.scheduled_plan,
            scheduled_period=record.scheduled_period,
            renewal_cents=None
            if record.cancel_at_period_end
            else renews_as.price_cents(renews_period),
            billed=record.dodo_subscription_id is not None,
        )

    async def checkout(self, db: AsyncSession, user_id: str, body: PlanChoice) -> CheckoutResponse:
        if not dodo.is_configured():
            raise HTTPException(503, NOT_CONFIGURED)
        user = await users.get(db, user_id)
        if user is None:
            raise HTTPException(404, "Not found")
        record = await account_subscriptions.ensure(db, user_id)
        if record.dodo_subscription_id and (live(record) or record.status in OPEN_STATUSES):
            raise HTTPException(
                409, "You already have a paid plan, so change it on the plan page instead."
            )
        customer = (
            {"customer_id": record.dodo_customer_id}
            if record.dodo_customer_id
            else {"email": user.email, "name": user.name or user.email}
        )
        try:
            url = await dodo.create_checkout(
                body.plan, body.period, customer, {"meelu_user_id": user_id}
            )
        except dodo.DodoError as exc:
            log.error("subscription.checkout.dodo_failed", user_id=user_id, error=str(exc))
            raise HTTPException(502, "The payment page could not be opened. Try again.") from exc
        return CheckoutResponse(checkout_url=url)

    async def checkout_credits(
        self, db: AsyncSession, user_id: str, body: CreditPackChoice
    ) -> CheckoutResponse:
        if not dodo.packs_configured():
            raise HTTPException(503, PACKS_NOT_CONFIGURED)
        record = await account_subscriptions.ensure(db, user_id)
        if not plan_of(record).ai:
            raise HTTPException(402, PACKS_NEED_A_PLAN)
        user = await users.get(db, user_id)
        if user is None:
            raise HTTPException(404, "Not found")
        customer = (
            {"customer_id": record.dodo_customer_id}
            if record.dodo_customer_id
            else {"email": user.email, "name": user.name or user.email}
        )
        try:
            url = await dodo.create_pack_checkout(
                body.quantity,
                customer,
                {"meelu_user_id": user_id, "meelu_credit_packs": str(body.quantity)},
            )
        except dodo.DodoError as exc:
            log.error("subscription.credit_checkout.dodo_failed", user_id=user_id, error=str(exc))
            raise HTTPException(502, "The payment page could not be opened. Try again.") from exc
        return CheckoutResponse(checkout_url=url)

    async def credit_grants(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[CreditGrantRecord]:
        await credits.ensure_monthly(db, user_id)
        return await credit_grants.page(db, user_id, paging)

    async def preview_change(
        self, db: AsyncSession, user_id: str, body: PlanChoice
    ) -> ChangePreview:
        record = await self._manageable(db, user_id)
        self._not_current(record, body)
        current, target = plan(record.plan), PLANS_BY_KEY[body.plan]
        period = record.period or "monthly"
        new_price = target.price_cents(body.period)
        if not is_upgrade(current, period, target, body.period):
            return ChangePreview(
                plan=body.plan,
                period=body.period,
                timing="renewal",
                charge_today_cents=0,
                renewal_cents=new_price,
                effective_at=record.current_period_end,
            )
        left = remaining_fraction(record, datetime.now(UTC))
        old_price = current.price_cents(period)
        if body.period == period:
            charge = (new_price - old_price) * left
        else:
            charge = new_price - old_price * left
        return ChangePreview(
            plan=body.plan,
            period=body.period,
            timing="now",
            charge_today_cents=max(math.ceil(charge), 0),
            renewal_cents=new_price,
            effective_at=None,
        )

    async def change(self, db: AsyncSession, user_id: str, body: PlanChoice) -> PlanResponse:
        record = await self._manageable(db, user_id)
        self._not_current(record, body)
        assert record.dodo_subscription_id
        current, target = plan(record.plan), PLANS_BY_KEY[body.plan]
        period = record.period or "monthly"
        upgrade = is_upgrade(current, period, target, body.period)
        if upgrade:
            await credits.ensure_monthly(db, user_id)
        try:
            await dodo.change_plan(
                record.dodo_subscription_id,
                body.plan,
                body.period,
                now=upgrade,
                replace_scheduled=record.scheduled_plan is not None or not upgrade,
                keep_cycle=not (period == "yearly" and body.period == "monthly"),
            )
        except dodo.DodoError as exc:
            log.error("subscription.change.dodo_failed", user_id=user_id, error=str(exc))
            raise HTTPException(
                402 if upgrade else 502, PAYMENT_FAILED if upgrade else SAVE_FAILED
            ) from exc
        if upgrade:
            await account_subscriptions.update(
                db, user_id, {"scheduled_plan": None, "scheduled_period": None}
            )
            await self.refresh(db, record)
            await self._grant_upgrade(db, user_id, record, current, target)
        else:
            await account_subscriptions.update(
                db, user_id, {"scheduled_plan": body.plan, "scheduled_period": body.period}
            )
        return await self.plan(db, user_id)

    async def _grant_upgrade(
        self,
        db: AsyncSession,
        user_id: str,
        before: SubscriptionRecord,
        old: Plan,
        target: Plan,
    ) -> None:
        now = datetime.now(UTC)
        start, end = credits.usage_window(before, now)
        after = await account_subscriptions.get(db, user_id)
        if credits.usage_window(after, now)[0] != start or plan_of(after).key != target.key:
            return
        difference = target.monthly_credits - old.monthly_credits
        prorated = math.ceil(difference * credits.month_left(start, end, now))
        if prorated <= 0:
            return
        await credits.grant_plan_credits(
            db,
            user_id,
            credits.UPGRADE,
            f"{credits.UPGRADE}:{start.isoformat()}:{target.key}",
            prorated,
            target,
            start,
        )

    async def cancel_change(self, db: AsyncSession, user_id: str) -> PlanResponse:
        record = await self._manageable(db, user_id)
        assert record.dodo_subscription_id
        if record.scheduled_plan is None:
            return await self.plan(db, user_id)
        try:
            await dodo.cancel_scheduled_change(record.dodo_subscription_id)
        except dodo.DodoError as exc:
            log.error("subscription.cancel_change.dodo_failed", user_id=user_id, error=str(exc))
            raise HTTPException(502, SAVE_FAILED) from exc
        await account_subscriptions.update(
            db, user_id, {"scheduled_plan": None, "scheduled_period": None}
        )
        return await self.plan(db, user_id)

    async def set_cancel(self, db: AsyncSession, user_id: str, cancel: bool) -> PlanResponse:
        record = await self._manageable(db, user_id)
        assert record.dodo_subscription_id
        try:
            await dodo.set_cancel_at_period_end(record.dodo_subscription_id, cancel)
        except dodo.DodoError as exc:
            log.error("subscription.cancel.dodo_failed", user_id=user_id, error=str(exc))
            raise HTTPException(502, SAVE_FAILED) from exc
        await account_subscriptions.update(db, user_id, {"cancel_at_period_end": cancel})
        return await self.plan(db, user_id)

    async def portal(self, db: AsyncSession, user_id: str) -> PortalResponse:
        record = await account_subscriptions.get(db, user_id)
        if not settings.dodo_payments_api_key:
            raise HTTPException(503, NOT_CONFIGURED)
        if record is None or not record.dodo_customer_id:
            raise HTTPException(404, "There is no billing account yet. Pick a plan first.")
        try:
            return PortalResponse(url=await dodo.portal_link(record.dodo_customer_id))
        except dodo.DodoError as exc:
            log.error("subscription.portal.dodo_failed", user_id=user_id, error=str(exc))
            raise HTTPException(502, "The billing page could not be opened. Try again.") from exc

    async def handle_webhook(
        self, db: AsyncSession, raw_body: bytes, headers: dict[str, str]
    ) -> None:
        try:
            dodo.verify_webhook(raw_body, headers)
        except dodo.DodoSignatureError as exc:
            log.warning("subscription.webhook.signature_rejected", error=str(exc))
            raise HTTPException(401, "Invalid webhook signature.") from exc
        event = json.loads(raw_body)
        kind = str(event.get("type") or "")
        data = event.get("data") or {}
        if kind == PAYMENT_SUCCEEDED:
            await self._pack_paid(db, data)
            return
        if not kind.startswith("subscription.") or not data.get("subscription_id"):
            return
        stamp = event.get("timestamp")
        event_at = parse_datetime(stamp, "timestamp") if isinstance(stamp, str) else None
        await self.apply(db, dodo.parse_subscription(data), event_at)

    async def _pack_paid(self, db: AsyncSession, data: dict) -> None:
        payment_id = data.get("payment_id")
        if not isinstance(payment_id, str) or not payment_id:
            log.warning("subscription.credit_pack.rejected", reason="no_payment_id")
            return
        if data.get("subscription_id") or data.get("subscription_ids"):
            return
        try:
            payment = await dodo.get_payment(payment_id)
        except dodo.DodoError as exc:
            log.error(
                "subscription.credit_pack.fetch_failed", payment_id=payment_id, error=str(exc)
            )
            raise HTTPException(502, "The payment could not be checked.") from exc
        try:
            paid = pack_payments.check(payment or {}, payment_id, dodo.credit_pack_product())
        except pack_payments.PackRejected as rejected:
            self._reject_pack(payment_id, rejected)
            return
        if await users.get(db, paid.user_id) is None:
            self._reject_pack(payment_id, pack_payments.PackRejected("unknown_user"))
            return
        record = await account_subscriptions.ensure(db, paid.user_id)
        if record.dodo_customer_id and paid.customer_id != record.dodo_customer_id:
            self._reject_pack(
                payment_id,
                pack_payments.PackRejected(
                    "customer_mismatch",
                    {"user_id": paid.user_id, "customer_id": paid.customer_id},
                ),
            )
            return
        if not record.dodo_customer_id and paid.customer_id:
            await account_subscriptions.update(
                db, paid.user_id, {"dodo_customer_id": paid.customer_id}
            )
        granted = await credits.grant_extra_credits(
            db,
            paid.user_id,
            credits.PACK,
            f"{credits.PACK}:{payment_id}",
            paid.credits,
            f"{paid.quantity} credit pack{'s' if paid.quantity > 1 else ''}, payment {payment_id}",
        )
        if granted:
            await waiting_service.wake_waiting(db, paid.user_id, None, ACCOUNT_INPUTS)
        log.info(
            "subscription.credit_pack.paid",
            user_id=paid.user_id,
            payment_id=payment_id,
            quantity=paid.quantity,
            credits=paid.credits,
            paid_cents=paid.paid_cents,
            expected_cents=paid.full_cents,
            underpaid=paid.underpaid,
            discounted=paid.discounted,
            duplicate=not granted,
        )

    def _reject_pack(self, payment_id: str, rejected: pack_payments.PackRejected) -> None:
        log.warning(
            "subscription.credit_pack.rejected",
            payment_id=payment_id,
            reason=rejected.reason,
            **rejected.details,
        )

    async def refresh(self, db: AsyncSession, record: SubscriptionRecord) -> None:
        assert record.dodo_subscription_id
        try:
            data = await dodo.get_subscription(record.dodo_subscription_id)
        except dodo.DodoError as exc:
            log.warning("subscription.refresh.failed", user_id=record.user_id, error=str(exc))
            return
        await self.apply(db, dodo.parse_subscription(data), None)

    async def apply(
        self, db: AsyncSession, sub: DodoSubscription, event_at: datetime | None
    ) -> None:
        found = await account_subscriptions.find_by_dodo_id(db, sub.subscription_id)
        user_id = found.user_id if found else sub.user_id
        if user_id is None or await users.get(db, user_id) is None:
            log.warning("subscription.webhook.unmatched", subscription_id=sub.subscription_id)
            return
        await account_subscriptions.ensure(db, user_id)
        record = await account_subscriptions.get_for_update(db, user_id)
        assert record is not None
        if event_at and record.dodo_event_at and event_at < record.dodo_event_at:
            log.info("subscription.webhook.stale", user_id=user_id, status=sub.status)
            return
        before = plan_of(record)
        new_plan = sub.plan or record.plan
        new_period = sub.period or record.period
        reached = (record.scheduled_plan, record.scheduled_period) == (new_plan, new_period)
        replacing = record.dodo_subscription_id not in (None, sub.subscription_id)
        await account_subscriptions.update(
            db,
            user_id,
            {
                "plan": new_plan,
                "period": new_period,
                "status": sub.status,
                "dodo_subscription_id": sub.subscription_id,
                "dodo_customer_id": sub.customer_id or record.dodo_customer_id,
                "current_period_start": sub.current_period_start,
                "current_period_end": sub.current_period_end,
                "cancel_at_period_end": sub.cancel_at_period_end,
                **(
                    {"scheduled_plan": None, "scheduled_period": None}
                    if reached or replacing
                    else {}
                ),
                **({"dodo_event_at": event_at} if event_at else {}),
            },
        )
        after = await self._plan_now(db, user_id)
        await credits.ensure_monthly(db, user_id)
        log.info("subscription.synced", user_id=user_id, status=sub.status, plan=after.key)
        await waiting_service.wake_waiting(db, user_id, None, ACCOUNT_INPUTS)
        if after.pages_per_site > before.pages_per_site:
            await self._start_crawls(db, user_id)

    async def grant(
        self,
        db: AsyncSession,
        user_id: str,
        plan_key: str,
        period: str,
        period_start: datetime,
        period_end: datetime,
    ) -> PlanResponse:
        if plan_key not in PLANS_BY_KEY or plan_key == FREE:
            raise HTTPException(404, f"No paid plan {plan_key}.")
        before = await self._plan_now(db, user_id)
        await account_subscriptions.ensure(db, user_id)
        await account_subscriptions.update(
            db,
            user_id,
            {
                "plan": plan_key,
                "period": period,
                "status": ACTIVE,
                "current_period_start": period_start,
                "current_period_end": period_end,
                "cancel_at_period_end": False,
                "scheduled_plan": None,
                "scheduled_period": None,
            },
        )
        await credits.ensure_monthly(db, user_id)
        await waiting_service.wake_waiting(db, user_id, None, ACCOUNT_INPUTS)
        if PLANS_BY_KEY[plan_key].pages_per_site > before.pages_per_site:
            await self._start_crawls(db, user_id)
        return await self.plan(db, user_id)

    async def add_credits(
        self, db: AsyncSession, user_id: str, amount: int, note: str | None
    ) -> CreditsView:
        await credits.grant_extra_credits(
            db, user_id, credits.ADMIN, f"{credits.ADMIN}:{uid('grant')}", amount, note
        )
        await waiting_service.wake_waiting(db, user_id, None, ACCOUNT_INPUTS)
        return await credits.view(db, user_id)

    async def account_plans(self, db: AsyncSession, user_ids: list[str]) -> dict[str, dict]:
        records = {r.user_id: r for r in await account_subscriptions.many(db, user_ids)}
        out: dict[str, dict] = {}
        for user_id in user_ids:
            record = records.get(user_id)
            current = plan_of(record)
            paid = record is not None and current.key != FREE
            out[user_id] = {
                "plan": AccountPlan(
                    key=current.key,
                    status=record.status if record else NONE,
                    period=record.period if paid and record else None,
                    current_period_end=record.current_period_end if paid and record else None,
                ),
                "credits": await credits.view(db, user_id),
            }
        return out

    async def _plan_now(self, db: AsyncSession, user_id: str) -> Plan:
        return plan_of(await account_subscriptions.get(db, user_id))

    async def _start_crawls(self, db: AsyncSession, user_id: str) -> None:
        for ref in await sites.list_refs(db, user_id=user_id):
            await crawl_job_service.start(
                db, user_id, ref.id, CrawlJobCreateRequest(trigger=PLAN_CRAWL)
            )

    async def _manageable(self, db: AsyncSession, user_id: str) -> SubscriptionRecord:
        record = await account_subscriptions.get(db, user_id)
        if record is None or not record.dodo_subscription_id or record.status != ACTIVE:
            raise HTTPException(
                409,
                "Your plan is not active right now, so it cannot be changed. "
                "Update your payment method or pick a plan first.",
            )
        if not dodo.is_configured():
            raise HTTPException(503, NOT_CONFIGURED)
        return record

    def _not_current(self, record: SubscriptionRecord, body: PlanChoice) -> None:
        if (record.plan, record.period) == (body.plan, body.period):
            raise HTTPException(409, "You are already on this plan.")


subscription_service = SubscriptionService()
