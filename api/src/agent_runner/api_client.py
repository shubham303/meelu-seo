from typing import Any

import httpx

from src.settings import settings

TIMEOUT = httpx.Timeout(120.0, connect=10.0)


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


async def meelu_api(
    path: str,
    api_key: str,
    *,
    site_id: str | None = None,
    method: str = "GET",
    params: dict[str, str] | None = None,
    body: Any = None,
) -> Any:
    headers = {"x-api-key": api_key, **({"x-meelu-site": site_id} if site_id else {})}
    async with httpx.AsyncClient(base_url=settings.agent_runner_api_url, timeout=TIMEOUT) as http:
        try:
            res = await http.request(
                method, f"/api/v1{path}", headers=headers, params=params, json=body
            )
        except httpx.HTTPError as exc:
            raise ApiError(502, f"The Meelu api is unreachable: {exc}") from exc
    try:
        payload = res.json()
    except ValueError:
        payload = {}
    if res.status_code >= 400:
        message = (payload.get("error") or {}).get("message") if isinstance(payload, dict) else None
        raise ApiError(res.status_code, message or f"{path} failed ({res.status_code})")
    return payload.get("data") if isinstance(payload, dict) else payload
