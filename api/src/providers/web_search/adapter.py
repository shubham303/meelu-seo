from datetime import date

from src.providers.registry import ProviderAdapter, VendorResponse

SEARCH = "search"


class WebSearchAdapter(ProviderAdapter):
    async def search(
        self,
        query: str,
        allowed_domains: list[str],
        excluded_domains: list[str],
        after: date | None,
    ) -> VendorResponse:
        raise self.unsupported(SEARCH)
