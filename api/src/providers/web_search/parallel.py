from datetime import date
from typing import Any

from src.providers.errors import ProviderRequestError
from src.providers.http import vendor_request
from src.providers.registry import VendorResponse
from src.providers.web_search.adapter import SEARCH, WebSearchAdapter
from src.settings import settings

MAX_RESULTS = 10
MAX_EXCERPT_CHARS = 1500
COST_PER_SEARCH_MICROS = 1_000
TIMEOUT_S = 30


def search_body(
    query: str, allowed_domains: list[str], excluded_domains: list[str], after: date | None
) -> dict[str, Any]:
    policy: dict[str, Any] = {}
    if allowed_domains:
        policy["include_domains"] = allowed_domains
    elif excluded_domains:
        policy["exclude_domains"] = excluded_domains
    if after is not None:
        policy["after_date"] = after.isoformat()
    settings_: dict[str, Any] = {
        "max_results": MAX_RESULTS,
        "excerpt_settings": {"max_chars_per_result": MAX_EXCERPT_CHARS},
    }
    if policy:
        settings_["source_policy"] = policy
    return {
        "objective": query,
        "search_queries": [query],
        "mode": "fast",
        "advanced_settings": settings_,
    }


def results_of(body: dict[str, Any]) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for item in body.get("results") or []:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        if not url or url in found:
            continue
        excerpt = "\n".join(str(e).strip() for e in item.get("excerpts") or [] if str(e).strip())
        found[url] = {
            "url": url,
            "title": str(item.get("title") or "").strip() or None,
            "excerpt": excerpt[:MAX_EXCERPT_CHARS] or None,
            "published_on": item.get("publish_date") or None,
        }
    return list(found.values())


class ParallelAdapter(WebSearchAdapter):
    id = "parallel"
    name = "Parallel"
    capabilities = frozenset({SEARCH})

    def configured(self) -> bool:
        return bool(settings.parallel_api_key)

    async def search(
        self,
        query: str,
        allowed_domains: list[str],
        excluded_domains: list[str],
        after: date | None,
    ) -> VendorResponse:
        body = await vendor_request(
            self.id,
            settings.parallel_base_url.rstrip("/") + "/v1/search",
            method="POST",
            headers={"x-api-key": settings.parallel_api_key.strip()},
            json_body=search_body(query, allowed_domains, excluded_domains, after),
            timeout_s=TIMEOUT_S,
        )
        if not isinstance(body, dict):
            raise ProviderRequestError(self.id, 502, "Parallel returned no search results", body)
        return VendorResponse({"results": results_of(body)}, COST_PER_SEARCH_MICROS)
