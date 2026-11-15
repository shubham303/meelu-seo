import asyncio
import time
from typing import Any

from src.llm.schemas import LlmModelResponse
from src.providers.errors import ProviderRequestError
from src.providers.http import vendor_request
from src.settings import settings

PROVIDER_ID = "openrouter"


def _priced(value: Any) -> bool:
    try:
        return float(value) >= 0
    except (TypeError, ValueError):
        return False


def _offered(entry: dict[str, Any]) -> bool:
    model_id = entry.get("id")
    if not isinstance(model_id, str) or ":" in model_id or model_id.startswith("~"):
        return False
    pricing = entry.get("pricing") or {}
    return (
        "tools" in (entry.get("supported_parameters") or [])
        and _priced(pricing.get("prompt"))
        and _priced(pricing.get("completion"))
    )


def _model(entry: dict[str, Any]) -> LlmModelResponse:
    return LlmModelResponse(id=entry["id"], context_length=int(entry.get("context_length") or 0))


class ModelCatalog:
    def __init__(self) -> None:
        self._by_id: dict[str, LlmModelResponse] = {}
        self._fetched_at = 0.0
        self._lock = asyncio.Lock()

    async def download(self) -> list[dict[str, Any]]:
        body = await vendor_request(PROVIDER_ID, f"{settings.openrouter_base_url}/v1/models")
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, list):
            raise ProviderRequestError(PROVIDER_ID, 502, "OpenRouter returned no model list", body)
        return [e for e in data if isinstance(e, dict)]

    def _fresh(self) -> bool:
        return (
            bool(self._by_id)
            and time.monotonic() - self._fetched_at < settings.llm_catalog_ttl_seconds
        )

    async def get(self, model_id: str) -> LlmModelResponse | None:
        if not self._fresh():
            async with self._lock:
                if not self._fresh():
                    entries = await self.download()
                    self._by_id = {e["id"]: _model(e) for e in entries if _offered(e)}
                    self._fetched_at = time.monotonic()
        return self._by_id.get(model_id)


model_catalog = ModelCatalog()
