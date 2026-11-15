from dataclasses import dataclass
from typing import Literal

from src.settings import settings

FREE = "free"
PlanKey = Literal["free", "starter", "growth", "pro"]
PaidPlanKey = Literal["starter", "growth", "pro"]
Period = Literal["monthly", "yearly"]
PERIODS: tuple[str, ...] = ("monthly", "yearly")
MICROS_PER_CREDIT = 10_000
MAX_CREDIT_PACKS = 10
BILLING_CURRENCY = "USD"

FREE_DESKS: tuple[str, ...] = ("technical-seo", "content")
ALL_DESKS: tuple[str, ...] = (
    "overview",
    "profile",
    "seo",
    "technical-seo",
    "internal-links",
    "analytics",
    "backlinks",
    "content",
    "geo",
    "local-seo",
    "social",
    "email",
    "cms",
    "crm",
    "docs",
    "community",
    "issues",
)


@dataclass(frozen=True)
class Plan:
    key: str
    name: str
    rank: int
    monthly_cents: int
    yearly_cents: int
    max_sites: int
    pages_per_site: int
    monthly_credits: int
    desks: tuple[str, ...]
    background_ai: bool

    @property
    def rollover_credits(self) -> int:
        return self.monthly_credits * settings.plan_rollover_months

    def price_cents(self, period: str) -> int:
        return self.yearly_cents if period == "yearly" else self.monthly_cents

    def monthly_equivalent_cents(self, period: str) -> float:
        return self.yearly_cents / 12 if period == "yearly" else self.monthly_cents


PLANS: tuple[Plan, ...] = (
    Plan(FREE, "Free", 0, 0, 0, 1, 1_000, 100, FREE_DESKS, False),
    Plan("starter", "Starter", 1, 3_900, 39_000, 1, 5_000, 1_500, ALL_DESKS, True),
    Plan("growth", "Growth", 2, 9_900, 99_000, 3, 10_000, 5_000, ALL_DESKS, True),
    Plan("pro", "Pro", 3, 19_900, 199_000, 10, 25_000, 10_000, ALL_DESKS, True),
)

PLANS_BY_KEY: dict[str, Plan] = {p.key: p for p in PLANS}
FREE_PLAN = PLANS_BY_KEY[FREE]
TOP_PLAN = max(PLANS, key=lambda p: p.rank)


def plan(key: str | None) -> Plan:
    return PLANS_BY_KEY.get(key or FREE, FREE_PLAN)


def product_id(plan_key: str, period: str) -> str:
    return str(getattr(settings, f"dodo_payments_{plan_key}_{period}_product_id", "") or "")


def credit_pack_product_id() -> str:
    return settings.dodo_payments_credit_pack_product_id


def plan_of_product(product: str | None) -> tuple[str, str] | None:
    return next(
        (
            (p.key, period)
            for p in PLANS
            if p.key != FREE
            for period in PERIODS
            if product and product_id(p.key, period) == product
        ),
        None,
    )


def catalog_configured() -> bool:
    return all(product_id(p.key, period) for p in PLANS if p.key != FREE for period in PERIODS)


def is_upgrade(current: Plan, current_period: str, target: Plan, target_period: str) -> bool:
    if target.rank != current.rank:
        return target.rank > current.rank
    return current_period == "monthly" and target_period == "yearly"


def desk_allowed(desk: str, current: Plan) -> bool:
    return desk in current.desks
