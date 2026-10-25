from src.agent.context import current
from src.agent.server import tool
from src.providers.registry import Caller
from src.providers.web_search.schemas import WebSearchRequest, WebSearchResponse
from src.providers.web_search.service import web_search as facade

DOMAIN = "web-search"


@tool(provider=DOMAIN)
async def web_search(
    query: str,
    allowed_domains: list[str] | None = None,
    excluded_domains: list[str] | None = None,
    after_date: str | None = None,
) -> dict:
    """Search the open web; returns up to ten results, each a URL, title, excerpt and
    publish date when known. allowed_domains keeps only those sites (reddit.com finds Reddit
    threads); after_date (YYYY-MM-DD) keeps only pages published since."""
    request = WebSearchRequest(
        query=query,
        allowed_domains=allowed_domains or [],
        excluded_domains=excluded_domains or [],
        after_date=after_date,
    )
    ctx = current()
    found = await facade.search(
        Caller(user_id=ctx.user_id, site_id=ctx.site_id),
        request.query,
        request.allowed_domains,
        request.excluded_domains,
        request.after_date,
    )
    return WebSearchResponse.model_validate(found).model_dump(mode="json", exclude_none=True)
