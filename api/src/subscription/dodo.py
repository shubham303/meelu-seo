import base64
import hashlib
import hmac
import time
from datetime import datetime
from typing import Any

import httpx

from src.core.schemas import parse_datetime
from src.settings import settings
from src.subscription import plans
from src.subscription.schemas import DodoSubscription

SIGNATURE_TOLERANCE_SECONDS = 300
TIMEOUT_SECONDS = 20


class DodoError(Exception):
    pass


class DodoSignatureError(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.dodo_payments_api_key) and plans.catalog_configured()


def credit_pack_product() -> str:
    return plans.credit_pack_product_id()


def packs_configured() -> bool:
    return bool(settings.dodo_payments_api_key) and bool(credit_pack_product())


def _url(path: str) -> str:
    return f"{settings.dodo_payments_base_url.rstrip('/')}{path}"


async def _request(
    method: str,
    path: str,
    json: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> Any:
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        response = await client.request(
            method,
            _url(path),
            json=json,
            params=params,
            headers={"Authorization": f"Bearer {settings.dodo_payments_api_key}"},
        )
    if response.status_code >= 400:
        raise DodoError(
            f"Dodo Payments refused the request ({response.status_code}): {response.text[:300]}"
        )
    if response.status_code == 204 or not response.content:
        return None
    return response.json()


async def create_checkout(
    plan_key: str,
    period: str,
    customer: dict[str, str],
    metadata: dict[str, str],
) -> str:
    return await _checkout(plans.product_id(plan_key, period), 1, customer, metadata)


async def create_pack_checkout(
    quantity: int, customer: dict[str, str], metadata: dict[str, str]
) -> str:
    return await _checkout(credit_pack_product(), quantity, customer, metadata)


async def _checkout(
    product_id: str, quantity: int, customer: dict[str, str], metadata: dict[str, str]
) -> str:
    data = await _request(
        "POST",
        "/checkouts",
        json={
            "product_cart": [{"product_id": product_id, "quantity": quantity}],
            "customer": customer,
            "billing_currency": plans.BILLING_CURRENCY,
            "return_url": settings.dodo_payments_return_url,
            "metadata": metadata,
        },
    )
    url = (data or {}).get("checkout_url")
    if not url:
        raise DodoError("Dodo Payments returned no checkout URL.")
    return url


async def get_payment(payment_id: str) -> dict[str, Any]:
    return await _request("GET", f"/payments/{payment_id}")


async def get_subscription(subscription_id: str) -> dict[str, Any]:
    return await _request("GET", f"/subscriptions/{subscription_id}")


async def change_plan(
    subscription_id: str,
    plan_key: str,
    period: str,
    *,
    now: bool,
    replace_scheduled: bool,
    keep_cycle: bool = True,
) -> None:
    body: dict[str, Any] = {
        "product_id": plans.product_id(plan_key, period),
        "quantity": 1,
        "cancel_scheduled_change_plan": replace_scheduled,
    }
    if now:
        body |= {
            "proration_billing_mode": "prorated_immediately_keep_cycle"
            if keep_cycle
            else "prorated_immediately",
            "effective_at": "immediately",
            "on_payment_failure": "prevent_change",
        }
    else:
        body |= {"proration_billing_mode": "do_not_bill", "effective_at": "next_billing_date"}
    await _request("POST", f"/subscriptions/{subscription_id}/change-plan", json=body)


async def cancel_scheduled_change(subscription_id: str) -> None:
    await _request("DELETE", f"/subscriptions/{subscription_id}/change-plan/scheduled")


async def set_cancel_at_period_end(subscription_id: str, cancel: bool) -> None:
    await _request(
        "PATCH",
        f"/subscriptions/{subscription_id}",
        json={"cancel_at_next_billing_date": cancel},
    )


async def portal_link(customer_id: str) -> str:
    data = await _request(
        "POST",
        f"/customers/{customer_id}/customer-portal/session",
        params={"return_url": settings.dodo_payments_return_url},
    )
    link = (data or {}).get("link")
    if not link:
        raise DodoError("Dodo Payments returned no portal link.")
    return link


def _when(value: Any) -> datetime | None:
    return parse_datetime(value, "date") if isinstance(value, str) and value else None


def parse_subscription(data: dict[str, Any]) -> DodoSubscription:
    customer = data.get("customer") or {}
    metadata = data.get("metadata") or {}
    found = plans.plan_of_product(data.get("product_id"))
    return DodoSubscription(
        subscription_id=data["subscription_id"],
        customer_id=customer.get("customer_id"),
        user_id=metadata.get("meelu_user_id"),
        status=str(data.get("status") or "pending"),
        plan=found[0] if found else None,
        period=found[1] if found else None,
        current_period_start=_when(data.get("previous_billing_date")),
        current_period_end=_when(data.get("next_billing_date")),
        cancel_at_period_end=bool(data.get("cancel_at_next_billing_date")),
    )


def verify_webhook(raw_body: bytes, headers: dict[str, str]) -> None:
    secret = settings.dodo_payments_webhook_secret
    if not secret:
        raise DodoSignatureError("Dodo webhook secret is not configured.")

    webhook_id = headers.get("webhook-id")
    timestamp = headers.get("webhook-timestamp")
    signatures = headers.get("webhook-signature")
    if not webhook_id or not timestamp or not signatures:
        raise DodoSignatureError("Missing webhook signature headers.")

    try:
        sent_at = int(timestamp)
    except ValueError as e:
        raise DodoSignatureError("Invalid webhook timestamp.") from e
    if abs(time.time() - sent_at) > SIGNATURE_TOLERANCE_SECONDS:
        raise DodoSignatureError("Webhook timestamp is outside the allowed window.")

    key = base64.b64decode(secret.removeprefix("whsec_"))
    signed = f"{webhook_id}.{timestamp}.".encode() + raw_body
    expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()

    for entry in signatures.split():
        version, _, signature = entry.partition(",")
        if version == "v1" and hmac.compare_digest(signature, expected):
            return
    raise DodoSignatureError("Webhook signature does not match.")
