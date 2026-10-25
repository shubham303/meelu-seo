from datetime import date

from src.providers.registry import Caller, ProviderFacade
from src.providers.web_search.adapter import SEARCH
from src.providers.web_search.parallel import ParallelAdapter


class WebSearch(ProviderFacade):
    domain = "web-search"
    label = "web search"

    async def search(
        self,
        caller: Caller,
        query: str,
        allowed_domains: list[str],
        excluded_domains: list[str],
        after: date | None,
    ) -> dict:
        return await self.fetch(
            caller,
            SEARCH,
            lambda _: {
                "query": query,
                "allowed": allowed_domains,
                "excluded": excluded_domains,
                "after": after.isoformat() if after else None,
            },
            lambda a: a.search(query, allowed_domains, excluded_domains, after),
            None,
        )


web_search = WebSearch([ParallelAdapter()])
