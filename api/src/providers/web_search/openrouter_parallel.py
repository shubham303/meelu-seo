from typing import Any

from src.providers.errors import ProviderRequestError
from src.providers.http import vendor_request
from src.providers.json_data_extractor.openrouter_deepseek import micros_of
from src.providers.registry import VendorResponse
from src.providers.web_search.adapter import SEARCH, WebSearchAdapter
from src.settings import settings

ANTHROPIC_VERSION = "2023-06-01"
MAX_RESULTS = 10
MAX_OUTPUT_TOKENS = 64
MAX_EXCERPT_CHARS = 1500
TIMEOUT_S = 90


def search_prompt(query: str) -> str:
    return f"Run one web search with exactly this query, then stop:\n{query}"


def search_tool(allowed_domains: list[str], excluded_domains: list[str]) -> dict[str, Any]:
    parameters: dict[str, Any] = {"engine": "parallel", "mode": "fast", "max_results": MAX_RESULTS}
    if allowed_domains:
        parameters["allowed_domains"] = allowed_domains
    if excluded_domains:
        parameters["excluded_domains"] = excluded_domains
    return {"type": "openrouter:web_search", "parameters": parameters}


def results_of(body: dict[str, Any]) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for block in body.get("content") or []:
        for cite in (block.get("citations") or []) if isinstance(block, dict) else []:
            if not isinstance(cite, dict) or cite.get("type") != "web_search_result_location":
                continue
            url = str(cite.get("url") or "").strip()
            if not url or url in found:
                continue
            found[url] = {
                "url": url,
                "title": str(cite.get("title") or "").strip() or None,
                "excerpt": str(cite.get("cited_text") or "").strip()[:MAX_EXCERPT_CHARS] or None,
            }
    return list(found.values())


class OpenRouterParallelAdapter(WebSearchAdapter):
    id = "openrouter-parallel"
    name = "OpenRouter · Parallel"
    capabilities = frozenset({SEARCH})

    def configured(self) -> bool:
        return bool(settings.openrouter_api_key)

    def headers(self) -> dict[str, str]:
        return {
            "authorization": f"Bearer {settings.openrouter_api_key.strip()}",
            "anthropic-version": ANTHROPIC_VERSION,
            "x-title": "Meelu",
        }

    async def search(
        self, query: str, allowed_domains: list[str], excluded_domains: list[str]
    ) -> VendorResponse:
        body = await vendor_request(
            self.id,
            settings.openrouter_base_url.rstrip("/") + "/v1/messages",
            method="POST",
            headers=self.headers(),
            json_body={
                "model": settings.openrouter_model,
                "max_tokens": MAX_OUTPUT_TOKENS,
                "thinking": {"type": "disabled"},
                "messages": [{"role": "user", "content": search_prompt(query)}],
                "tools": [search_tool(allowed_domains, excluded_domains)],
                "tool_choice": {"type": "any"},
                "max_tool_calls": 1,
            },
            timeout_s=TIMEOUT_S,
        )
        if not isinstance(body, dict):
            raise ProviderRequestError(self.id, 502, "OpenRouter returned no search results", body)
        return VendorResponse({"results": results_of(body)}, micros_of(body.get("usage") or {}))
