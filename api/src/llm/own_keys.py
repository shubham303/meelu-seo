import time
from dataclasses import dataclass

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.sealed import seal, unseal
from src.llm.catalog import model_catalog
from src.llm.repositories.own_keys import llm_own_keys
from src.llm.schemas import (
    OWN_KEY_PROVIDERS,
    OwnKeysResponse,
    OwnKeyUpdateRequest,
    OwnKeyView,
    OwnModelResponse,
)
from src.providers.errors import ProviderRequestError
from src.providers.http import client
from src.settings import settings

ANTHROPIC_VERSION = "2023-06-01"
OWN_MODEL_PREFIX = "own:"
MODEL_LIST_SECONDS = 6 * 60 * 60
PROVIDER_LABEL = {"anthropic": "Anthropic", "openrouter": "OpenRouter"}


@dataclass(frozen=True)
class OwnKey:
    provider: str
    api_key: str
    default_model: str


def parse_own_model(value: str | None) -> tuple[str, str] | None:
    if not value or not value.startswith(OWN_MODEL_PREFIX):
        return None
    provider, _, model = value[len(OWN_MODEL_PREFIX) :].partition("/")
    if provider not in OWN_KEY_PROVIDERS or not model:
        return None
    return provider, model


def key_preview(raw: str) -> str:
    return f"{raw[:7]}…{raw[-4:]}" if len(raw) > 14 else "…"


class OwnKeyService:
    def __init__(self) -> None:
        self._models: dict[tuple[str, str], tuple[float, list[OwnModelResponse]]] = {}

    def _provider(self, provider: str) -> str:
        if provider not in OWN_KEY_PROVIDERS:
            raise HTTPException(404, f"Unknown provider {provider!r}.")
        return provider

    async def describe(self, db: AsyncSession, user_id: str) -> OwnKeysResponse:
        saved = {r.provider: r for r in await llm_own_keys.list(db, user_id)}
        views = {
            p: OwnKeyView(
                saved=True, preview=saved[p].preview, default_model=saved[p].default_model
            )
            if p in saved
            else OwnKeyView(saved=False)
            for p in OWN_KEY_PROVIDERS
        }
        return OwnKeysResponse(**views)

    async def save(
        self, db: AsyncSession, user_id: str, provider: str, body: OwnKeyUpdateRequest
    ) -> OwnKeysResponse:
        self._provider(provider)
        existing = await self.key(db, user_id, provider)
        raw = (body.api_key or "").strip() or (existing.api_key if existing else "")
        if not raw:
            raise HTTPException(400, f"Paste a {PROVIDER_LABEL[provider]} API key first.")
        models = await self.fetch_models(provider, raw)
        wanted = (body.default_model or "").strip() or (existing.default_model if existing else "")
        chosen = self._pick_default(provider, models, wanted)
        self._models[(provider, raw)] = (time.monotonic(), models)
        await llm_own_keys.upsert(db, user_id, provider, seal(raw), key_preview(raw), chosen)
        return await self.describe(db, user_id)

    async def remove(self, db: AsyncSession, user_id: str, provider: str) -> OwnKeysResponse:
        self._provider(provider)
        await llm_own_keys.delete(db, user_id, provider)
        return await self.describe(db, user_id)

    async def models(self, db: AsyncSession, user_id: str, provider: str) -> list[OwnModelResponse]:
        self._provider(provider)
        own = await self.key(db, user_id, provider)
        if own is None:
            return []
        cached = self._models.get((provider, own.api_key))
        if cached and time.monotonic() - cached[0] < MODEL_LIST_SECONDS:
            return cached[1]
        models = await self.fetch_models(provider, own.api_key)
        self._models[(provider, own.api_key)] = (time.monotonic(), models)
        return models

    async def key(self, db: AsyncSession, user_id: str, provider: str) -> OwnKey | None:
        row = await llm_own_keys.get(db, user_id, provider)
        if row is None:
            return None
        raw = unseal(row.key_sealed)
        if raw is None:
            return None
        return OwnKey(provider=provider, api_key=raw, default_model=row.default_model)

    async def first_key(self, db: AsyncSession, user_id: str) -> OwnKey | None:
        for provider in OWN_KEY_PROVIDERS:
            own = await self.key(db, user_id, provider)
            if own is not None and own.default_model:
                return own
        return None

    def _pick_default(self, provider: str, models: list[OwnModelResponse], wanted: str) -> str:
        ids = [m.id for m in models]
        if wanted and wanted in ids:
            return wanted
        preferred = "haiku" if provider == "anthropic" else settings.llm_default_model
        return next((i for i in ids if preferred in i), ids[0] if ids else "")

    async def fetch_models(self, provider: str, api_key: str) -> list[OwnModelResponse]:
        if provider == "anthropic":
            return await self._anthropic_models(api_key)
        return await self._openrouter_models(api_key)

    async def _anthropic_models(self, api_key: str) -> list[OwnModelResponse]:
        try:
            res = await client().get(
                f"{settings.anthropic_base_url}/v1/models",
                params={"limit": 100},
                headers={"x-api-key": api_key, "anthropic-version": ANTHROPIC_VERSION},
                timeout=15.0,
            )
        except httpx.HTTPError:
            raise HTTPException(502, "Anthropic could not be reached to check this key.")
        if res.status_code in (401, 403):
            raise HTTPException(400, "Anthropic did not accept this API key.")
        if res.status_code >= 400:
            raise HTTPException(502, f"Anthropic answered {res.status_code} when listing models.")
        data = res.json().get("data") or []
        return [
            OwnModelResponse(id=m["id"], name=m.get("display_name") or m["id"])
            for m in data
            if isinstance(m, dict) and isinstance(m.get("id"), str)
        ]

    async def _openrouter_models(self, api_key: str) -> list[OwnModelResponse]:
        try:
            res = await client().get(
                f"{settings.openrouter_base_url}/v1/key",
                headers={"authorization": f"Bearer {api_key}"},
                timeout=15.0,
            )
        except httpx.HTTPError:
            raise HTTPException(502, "OpenRouter could not be reached to check this key.")
        if res.status_code in (401, 403):
            raise HTTPException(400, "OpenRouter did not accept this API key.")
        if res.status_code >= 400:
            raise HTTPException(
                502, f"OpenRouter answered {res.status_code} when checking the key."
            )
        try:
            listed = await model_catalog.models()
        except ProviderRequestError:
            raise HTTPException(503, "The OpenRouter model list is unavailable. Try again.")
        return [OwnModelResponse(id=m.id, name=m.name) for m in listed]


own_key_service = OwnKeyService()
