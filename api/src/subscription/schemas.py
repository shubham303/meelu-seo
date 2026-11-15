from datetime import datetime

from pydantic import Field

from src.core.schemas import EntityModel, JsDateTime, RequestModel
from src.subscription.plans import MAX_CREDIT_PACKS, PaidPlanKey, Period


class SubscriptionRecord(EntityModel):
    user_id: str
    plan: str
    period: str | None
    status: str
    dodo_subscription_id: str | None
    dodo_customer_id: str | None
    current_period_start: datetime | None
    current_period_end: datetime | None
    cancel_at_period_end: bool
    scheduled_plan: str | None
    scheduled_period: str | None
    plan_credits_micros: int
    extra_credits_micros: int
    settled_usage_micros: int
    dodo_event_at: datetime | None


class DodoSubscription(EntityModel):
    subscription_id: str
    customer_id: str | None
    user_id: str | None
    status: str
    plan: str | None
    period: str | None
    current_period_start: datetime | None
    current_period_end: datetime | None
    cancel_at_period_end: bool


class PlanOffer(EntityModel):
    key: str
    name: str
    rank: int
    monthly_cents: int
    yearly_cents: int
    max_sites: int
    pages_per_site: int
    monthly_credits: int
    rollover_credits: int
    desks: list[str]


class CurrentPlan(EntityModel):
    keep_null = frozenset(
        {"period", "currentPeriodEnd", "scheduledPlan", "scheduledPeriod", "renewalCents"}
    )

    plan: str
    period: str | None
    status: str
    current_period_end: JsDateTime | None
    cancel_at_period_end: bool
    scheduled_plan: str | None
    scheduled_period: str | None
    renewal_cents: int | None
    billed: bool


class CreditsView(EntityModel):
    balance: int
    plan_credits: int
    extra_credits: int
    monthly_grant: int
    granted_this_month: int
    used_this_month: int
    rollover_months: int
    rollover_cap: int
    next_grant_at: JsDateTime
    empty: bool


class CreditPackOffer(EntityModel):
    available: bool
    credits: int
    cents: int


class CreditPackChoice(RequestModel):
    quantity: int = Field(default=1, ge=1, le=MAX_CREDIT_PACKS)


class CreditGrantRecord(EntityModel):
    keep_null = frozenset({"plan", "note", "period_start"})

    id: str
    kind: str
    credits: int
    capped_credits: int
    plan: str | None
    period_start: JsDateTime | None
    note: str | None
    created_at: JsDateTime


class PlanResponse(EntityModel):
    plans: list[PlanOffer]
    current: CurrentPlan
    credits: CreditsView
    credit_pack: CreditPackOffer
    desks: list[str]
    checkout_available: bool
    portal_available: bool
    site_count: int
    max_sites: int
    contact_email: str


class PlanChoice(RequestModel):
    plan: PaidPlanKey
    period: Period


class CheckoutResponse(EntityModel):
    checkout_url: str


class ChangePreview(EntityModel):
    keep_null = frozenset({"effectiveAt"})

    plan: str
    period: str
    timing: str
    charge_today_cents: int
    renewal_cents: int
    effective_at: JsDateTime | None


class PortalResponse(EntityModel):
    url: str


class AccountPlan(EntityModel):
    keep_null = frozenset({"period", "currentPeriodEnd"})

    key: str
    status: str
    period: str | None
    current_period_end: JsDateTime | None


class WebhookResponse(EntityModel):
    received: bool = True
