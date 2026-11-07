from sqlalchemy.ext.asyncio import AsyncSession

from src.connected_apps.catalog import ANALYTICS, SEARCH_CONSOLE
from src.connected_apps.service import connected_app_service
from src.seo.site_search.repositories.site_search_sync import site_search_syncs
from src.seo.site_search.service import site_search_service
from src.seo.site_traffic.repositories.site_traffic_sync import site_traffic_syncs
from src.seo.site_traffic.service import site_traffic_service
from src.sites.repository import sites

FIRST_TRIGGER = "connect"


async def start_first_syncs(
    db: AsyncSession, user_id: str, site_id: str, connected: set[str]
) -> int:
    site = await sites.get(db, user_id, site_id)
    if site is None or site.status != "active":
        return 0
    started = 0
    if SEARCH_CONSOLE in connected and await site_search_syncs.latest(db, site_id) is None:
        result = await site_search_service.start_sync(db, user_id, site_id, FIRST_TRIGGER)
        started += int(result.started)
    if (
        ANALYTICS in connected
        and site.ga_property
        and not await site_traffic_syncs.list_recent(db, site_id, limit=1)
    ):
        result = await site_traffic_service.start_sync(db, user_id, site_id, FIRST_TRIGGER)
        started += int(result.started)
    return started


async def start_all_first_syncs(db: AsyncSession) -> int:
    await connected_app_service.activate_pending_sources(db)
    by_site: dict[tuple[str, str], set[str]] = {}
    for toolkit in (SEARCH_CONSOLE, ANALYTICS):
        for row in await connected_app_service.sources_connected(db, toolkit):
            by_site.setdefault((row.user_id, row.site_id), set()).add(toolkit)
    started = 0
    for (user_id, site_id), connected in by_site.items():
        started += await start_first_syncs(db, user_id, site_id, connected)
    return started
