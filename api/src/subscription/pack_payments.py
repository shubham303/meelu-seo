from dataclasses import dataclass, field
from typing import Any

from src.settings import settings
from src.subscription.plans import BILLING_CURRENCY, MAX_CREDIT_PACKS

SUCCEEDED = "succeeded"


@dataclass(frozen=True)
class PackPayment:
    payment_id: str
    user_id: str
    customer_id: str | None
    quantity: int
    credits: int
    paid_cents: int
    full_cents: int
    discounted: bool

    @property
    def underpaid(self) -> bool:
        return self.paid_cents < self.full_cents


@dataclass
class PackRejected(Exception):
    reason: str
    details: dict[str, Any] = field(default_factory=dict)


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def check(payment: dict[str, Any], payment_id: str, product: str) -> PackPayment:
    if not product:
        raise PackRejected("packs_not_configured")
    if payment.get("payment_id") != payment_id:
        raise PackRejected("payment_id_mismatch", {"fetched": payment.get("payment_id")})
    status = payment.get("status")
    if status != SUCCEEDED:
        raise PackRejected("not_succeeded", {"status": status})
    if payment.get("subscription_id") or payment.get("subscription_ids"):
        raise PackRejected("subscription_payment")

    cart = payment.get("product_cart") or []
    if not cart or not all(isinstance(item, dict) for item in cart):
        raise PackRejected("empty_cart")
    products = sorted({str(item.get("product_id")) for item in cart})
    if products != [product]:
        raise PackRejected("wrong_product", {"products": products})
    quantities = [_int(item.get("quantity")) for item in cart]
    if any(q is None or q <= 0 for q in quantities):
        raise PackRejected("bad_quantity", {"quantities": quantities})
    quantity = sum(q for q in quantities if q is not None)
    if quantity > MAX_CREDIT_PACKS:
        raise PackRejected("quantity_out_of_range", {"quantity": quantity})

    metadata = payment.get("metadata") or {}
    user_id = metadata.get("meelu_user_id")
    if not isinstance(user_id, str) or not user_id:
        raise PackRejected("no_user")
    ordered = metadata.get("meelu_credit_packs")
    if ordered != str(quantity):
        raise PackRejected("quantity_mismatch", {"ordered": ordered, "paid_for": quantity})

    currency = payment.get("currency")
    if currency != BILLING_CURRENCY:
        raise PackRejected("wrong_currency", {"currency": currency})
    total = _int(payment.get("total_amount"))
    tax = payment.get("tax")
    tax = 0 if tax is None else _int(tax)
    if total is None or tax is None or tax < 0:
        raise PackRejected("bad_amount", {"total": payment.get("total_amount"), "tax": tax})
    paid = total - tax
    full = quantity * settings.plan_credit_pack_cents
    full_credits = quantity * settings.plan_credit_pack_credits
    credits = (
        full_credits
        if paid >= full
        else paid * settings.plan_credit_pack_credits // settings.plan_credit_pack_cents
    )
    if credits <= 0:
        raise PackRejected("nothing_paid", {"paid_cents": paid, "expected_cents": full})

    customer = payment.get("customer") or {}
    return PackPayment(
        payment_id=payment_id,
        user_id=user_id,
        customer_id=customer.get("customer_id") if isinstance(customer, dict) else None,
        quantity=quantity,
        credits=min(credits, full_credits),
        paid_cents=paid,
        full_cents=full,
        discounted=bool(payment.get("discounts") or payment.get("discount_id")),
    )
