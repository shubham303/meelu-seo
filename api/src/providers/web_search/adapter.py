from src.providers.registry import ProviderAdapter, VendorResponse

SEARCH = "search"


class WebSearchAdapter(ProviderAdapter):
    async def search(
        self, query: str, allowed_domains: list[str], excluded_domains: list[str]
    ) -> VendorResponse:
        raise self.unsupported(SEARCH)
