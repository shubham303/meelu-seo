from src.agent.context import require_site
from src.agent.server import tool
from src.backlinks.schemas import (
    BacklinkDomainRemoved,
    BacklinkDomainRequest,
    BacklinkOpportunity,
    BacklinksFetched,
    DomainsRequest,
    OpportunitiesDismissed,
    Prospect,
    ProspectCreate,
)
from src.backlinks.service import backlink_service
from src.core.database import unit_of_work
from src.core.pagination import PaginationParams
from src.providers.registry import Caller

DESK = "backlinks"


@tool(writes=True, desk=DESK)
async def fetch_backlinks(domains: list[str]) -> BacklinksFetched:
    """Fetch the genuine backlinks of these domains (saved competitors or any domain the user
    names) into `site_backlinks`, replacing earlier ones, plus this website's own the first time.
    Only for the domains the user names; it spends vendor credit per domain."""
    ctx = require_site()
    body = DomainsRequest(domains=domains)
    async with unit_of_work() as db:
        return await backlink_service.fetch(
            db,
            Caller(user_id=ctx.user_id, site_id=ctx.site_id),
            ctx.user_id,
            ctx.site_id,
            ctx.site_domain,
            body.domains,
        )


@tool(desk=DESK)
async def list_backlink_opportunities(
    page: int = 1, page_size: int = 50
) -> list[BacklinkOpportunity]:
    """Domains linking to fetched domains but not to this website and not dismissed, most competitors linked first, as the Backlinks desk shows them.
    At most 100 per page."""
    ctx = require_site()
    async with unit_of_work() as db:
        found = await backlink_service.opportunities(
            db, ctx.site_id, ctx.site_domain, PaginationParams(page=page, page_size=page_size)
        )
    return found.data


@tool(writes=True, desk=DESK)
async def dismiss_backlink_opportunities(domains: list[str]) -> OpportunitiesDismissed:
    """Hide linking domains from the backlink opportunities for good, even after their
    backlinks are fetched again. Only when the user asks."""
    ctx = require_site()
    body = DomainsRequest(domains=domains)
    async with unit_of_work() as db:
        return await backlink_service.dismiss_opportunities(db, ctx.site_id, body.domains)


@tool(writes=True, desk=DESK)
async def remove_backlink_domain(domain: str) -> BacklinkDomainRemoved:
    """Delete every stored backlink from or to one domain, such as a competitor the user no
    longer tracks. It comes back if those backlinks are fetched again; dismiss a linking domain
    to keep it out of the opportunities for good. Only when the user asks."""
    ctx = require_site()
    body = BacklinkDomainRequest(domain=domain)
    async with unit_of_work() as db:
        return await backlink_service.remove_domain(db, ctx.site_id, body.domain)


@tool(writes=True, desk=DESK)
async def add_backlink_prospect(
    domain: str, page_url: str | None = None, note: str | None = None
) -> Prospect:
    """Add a site to this website's backlink opportunities by hand, with the page the link
    would go on and a one-line reason. Only for a site the user agreed to add."""
    ctx = require_site()
    body = ProspectCreate(domain=domain, page_url=page_url, note=note)
    async with unit_of_work() as db:
        return await backlink_service.add_prospect(db, ctx.user_id, ctx.site_id, body)
