import asyncio
import json
import os
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.llm.catalog import model_catalog
from src.llm.own_keys import (
    ANTHROPIC_VERSION,
    PROVIDER_LABEL,
    OwnKey,
    own_key_service,
    parse_own_model,
)
from src.llm.service import llm_service
from src.providers.errors import ProviderRequestError
from src.settings import settings

OUTPUT_CEILING = 8192
OUTPUT_SHARE = 0.2
JUDGE_MAX_TOKENS = 2048
JUDGE_TIMEOUT = 120.0
JUDGE_ATTEMPTS = 4
RETRYABLE = frozenset({408, 409, 429, 500, 502, 503, 504, 529})

PASSTHROUGH_ENV = frozenset(
    {
        "PATH",
        "LANG",
        "LC_ALL",
        "TERM",
        "TZ",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
        "NODE_EXTRA_CA_CERTS",
    }
)


class BillingBlockedError(Exception):
    pass


@dataclass(frozen=True)
class Limits:
    context: int
    output: int


@dataclass(frozen=True)
class Gateway:
    base_url: str
    api_key: str
    model: str
    own_provider: str | None = None
    headers: dict[str, str] = field(default_factory=dict)

    @property
    def charges_credits(self) -> bool:
        return self.own_provider is None


@dataclass(frozen=True)
class ResolvedLlm:
    gateway: Gateway
    limits: Limits | None


def output_cap(context: int) -> int:
    return max(1024, min(int(context * OUTPUT_SHARE), OUTPUT_CEILING))


def own_gateway(own: OwnKey, model: str) -> ResolvedLlm:
    base = (
        settings.anthropic_base_url if own.provider == "anthropic" else settings.openrouter_base_url
    )
    return ResolvedLlm(
        gateway=Gateway(base_url=base, api_key=own.api_key, model=model, own_provider=own.provider),
        limits=None,
    )


async def resolve_llm(
    db: AsyncSession,
    user_id: str,
    workspace_key: str,
    model: str | None,
    purpose: str,
    site_id: str | None,
) -> ResolvedLlm:
    if not model:
        model = (await llm_service.preference(db, user_id)).default_model
    own_model = parse_own_model(model)
    if own_model is not None:
        provider, chosen = own_model
        own = await own_key_service.key(db, user_id, provider)
        if own is None:
            raise HTTPException(
                400,
                f"This task uses your own {PROVIDER_LABEL[provider]} key, but no key is saved. "
                "Add it on the Connections page or pick a Meelu model.",
            )
        return own_gateway(own, chosen)
    chosen = model
    try:
        listed = await model_catalog.get(chosen)
    except ProviderRequestError:
        listed = None
    context = listed.context_length if listed else 0
    return ResolvedLlm(
        gateway=Gateway(
            base_url=f"{settings.agent_runner_api_url.rstrip('/')}/api/v1/llm",
            api_key=workspace_key,
            model=chosen,
            headers={"x-meelu-purpose": purpose, **({"x-meelu-site": site_id} if site_id else {})},
        ),
        limits=Limits(context=context, output=output_cap(context)) if context > 0 else None,
    )


def scrubbed_env() -> dict[str, str]:
    return {name: "" for name in os.environ if name not in PASSTHROUGH_ENV}


def llm_env(llm: ResolvedLlm, home: str) -> dict[str, str]:
    gateway = llm.gateway
    shared = {
        **scrubbed_env(),
        "HOME": home,
        "CLAUDE_CONFIG_DIR": os.path.join(home, ".claude"),
        "CLAUDE_AGENT_SDK_CLIENT_APP": "meelu-web/1.0",
        "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
        "CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS": "1",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "DISABLE_AUTOUPDATER": "1",
    }
    if gateway.own_provider == "anthropic":
        return {
            **shared,
            "ANTHROPIC_BASE_URL": gateway.base_url,
            "ANTHROPIC_API_KEY": gateway.api_key,
            "ANTHROPIC_AUTH_TOKEN": "",
        }
    model_env = {
        "ANTHROPIC_SMALL_FAST_MODEL": gateway.model,
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": gateway.model,
        "ANTHROPIC_DEFAULT_SONNET_MODEL": gateway.model,
        "ANTHROPIC_DEFAULT_OPUS_MODEL": gateway.model,
    }
    limits = (
        {
            "CLAUDE_CODE_MAX_CONTEXT_TOKENS": str(llm.limits.context),
            "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(llm.limits.output),
        }
        if llm.limits
        else {}
    )
    return {
        **shared,
        "ANTHROPIC_BASE_URL": gateway.base_url,
        "ANTHROPIC_AUTH_TOKEN": gateway.api_key,
        "ANTHROPIC_API_KEY": "",
        "ANTHROPIC_CUSTOM_HEADERS": "\n".join(f"{k}: {v}" for k, v in gateway.headers.items()),
        **model_env,
        **limits,
    }


def messages_request(gateway: Gateway) -> tuple[str, dict[str, str]]:
    url = f"{gateway.base_url.rstrip('/')}/v1/messages"
    base = {"anthropic-version": ANTHROPIC_VERSION, "content-type": "application/json"}
    if gateway.own_provider == "anthropic":
        return url, {**base, "x-api-key": gateway.api_key}
    return url, {**base, "authorization": f"Bearer {gateway.api_key}", **gateway.headers}


def _error_message(res: httpx.Response) -> str:
    try:
        payload = res.json()
    except ValueError:
        payload = None
    message = payload.get("error", {}).get("message") if isinstance(payload, dict) else None
    return message or f"the model endpoint answered {res.status_code}"


Judge = Callable[[str], Awaitable[str]]


def messages_judge(llm: ResolvedLlm, system: str, max_tokens: int = JUDGE_MAX_TOKENS) -> Judge:
    url, headers = messages_request(llm.gateway)
    cap = min(max_tokens, llm.limits.output if llm.limits else max_tokens)

    async def judge(prompt: str) -> str:
        body = json.dumps(
            {
                "model": llm.gateway.model,
                "max_tokens": cap,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
            }
        )
        async with httpx.AsyncClient(timeout=JUDGE_TIMEOUT) as http:
            for attempt in range(JUDGE_ATTEMPTS):
                try:
                    res = await http.post(url, headers=headers, content=body)
                except httpx.HTTPError:
                    if attempt + 1 >= JUDGE_ATTEMPTS:
                        raise
                    await asyncio.sleep(_delay(None, attempt))
                    continue
                if res.status_code < 400:
                    payload: dict[str, Any] = res.json()
                    return "".join(
                        b.get("text", "")
                        for b in payload.get("content", [])
                        if isinstance(b, dict) and b.get("type") == "text"
                    )
                if res.status_code == 402:
                    raise BillingBlockedError(_error_message(res))
                if res.status_code not in RETRYABLE or attempt + 1 >= JUDGE_ATTEMPTS:
                    raise RuntimeError(_error_message(res))
                await asyncio.sleep(_delay(res, attempt))
        raise RuntimeError("The model call failed.")

    return judge


def _delay(res: httpx.Response | None, attempt: int) -> float:
    after = res.headers.get("retry-after") if res is not None else None
    if after and after.replace(".", "", 1).isdigit() and float(after) > 0:
        return min(float(after), 30.0)
    return min(2**attempt, 15) + random.random() * 0.5


def json_of_text(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    fenced = raw.find("```")
    if fenced != -1:
        inner = raw[fenced + 3 :]
        inner = inner[4:] if inner.startswith("json") else inner
        end = inner.find("```")
        raw = inner[:end] if end != -1 else inner
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("The model returned no JSON object.")
    parsed = json.loads(raw[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("The model returned no JSON object.")
    return parsed
