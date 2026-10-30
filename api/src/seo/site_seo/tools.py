from src.agent.context import require_site
from src.agent.server import tool
from src.core.database import unit_of_work
from src.providers.registry import Caller
from src.seo.site_seo.schemas import CompetitorsChange, DomainsRequest
from src.seo.site_seo.service import site_seo_service

DESK = "seo"


def caller() -> Caller:
    ctx = require_site()
    return Caller(user_id=ctx.user_id, site_id=ctx.site_id)


@tool(writes=True, desk=DESK)
async def add_competitors(domains: list[str]) -> CompetitorsChange:
    """Save domains as this website's competitors with their domain rank. Saved domains are
    left as they are. Spends a little vendor credit."""
    ctx = require_site()
    body = DomainsRequest(domains=domains)
    async with unit_of_work() as db:
        return await site_seo_service.add_competitors(
            db, caller(), ctx.user_id, ctx.site_id, ctx.site_domain, body.domains
        )


@tool(writes=True, desk=DESK)
async def remove_competitors(domains: list[str]) -> CompetitorsChange:
    """Remove saved competitors that do not belong. Only when the user asks. Their fetched
    backlinks stay on the Backlinks desk until removed there."""
    ctx = require_site()
    body = DomainsRequest(domains=domains)
    async with unit_of_work() as db:
        return await site_seo_service.remove_competitors(db, ctx.site_id, body.domains)
