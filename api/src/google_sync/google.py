import asyncio
import random
from typing import Any

from src.connected_apps import composio

MAX_ATTEMPTS = 5
BACKOFF_CAP_S = 64.0
RETRY_STATUSES = frozenset({429, 500, 503})
QUOTA_REASONS = frozenset(
    {"quotaExceeded", "userRateLimitExceeded", "rateLimitExceeded", "RESOURCE_EXHAUSTED"}
)


class GoogleApiError(Exception):
    def __init__(self, status: int | None, reason: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.reason = reason


def _reason(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    error = payload.get("error")
    if not isinstance(error, dict):
        return ""
    errors = error.get("errors")
    if isinstance(errors, list) and errors and isinstance(errors[0], dict):
        return str(errors[0].get("reason") or "")
    return str(error.get("status") or "")


def _message(payload: Any, status: int) -> str:
    if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
        return str(payload["error"].get("message") or f"Google returned {status}")
    return f"Google returned {status}"


def _retryable(status: int, reason: str) -> bool:
    return status in RETRY_STATUSES or (status == 403 and reason in QUOTA_REASONS)


async def _backoff(attempt: int) -> None:
    await asyncio.sleep(random.random() * min(BACKOFF_CAP_S, 2**attempt))


async def call(
    account_id: str,
    url: str,
    body: Any = None,
    query: dict[str, str] | None = None,
) -> Any:
    method = "POST" if body is not None else "GET"
    retried_auth = False
    attempt = 0
    while True:
        res = await composio.proxy(account_id, method, url, body=body, query=query)
        status = int(res.get("status") or 0)
        payload = res.get("data")
        if 200 <= status < 300:
            return payload or {}
        if status == 401 and not retried_auth:
            retried_auth = True
            continue
        reason = _reason(payload)
        if _retryable(status, reason) and attempt < MAX_ATTEMPTS - 1:
            await _backoff(attempt)
            attempt += 1
            continue
        raise GoogleApiError(status, reason, _message(payload, status))
