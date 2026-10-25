from src.providers.registry import Caller, ProviderFacade
from src.providers.web_search.adapter import SEARCH
from src.providers.web_search.openrouter_parallel import OpenRouterParallelAdapter


class WebSearch(ProviderFacade):
    domain = "web-search"
    label = "web search"

    async def search(
        self,
        caller: Caller,
        query: str,
        allowed_domains: list[str],
        excluded_domains: list[str],
    ) -> dict:
        return await self.fetch(
            caller,
            SEARCH,
            lambda _: {"query": query, "allowed": allowed_domains, "excluded": excluded_domains},
            lambda a: a.search(query, allowed_domains, excluded_domains),
            None,
        )


web_search = WebSearch([OpenRouterParallelAdapter()])
