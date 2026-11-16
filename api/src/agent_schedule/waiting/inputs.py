from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import (
    ANALYTICS,
    BUSINESS_PROFILE,
    COMPETITOR_BACKLINKS,
    COMPETITORS,
    DAILY_DATA,
    HISTORY,
    HISTORY_DAYS,
    KEY_EVENTS,
    PAGE_EMBEDDINGS,
    PAGE_TYPES,
    PAGES,
    SEARCH_CONSOLE,
    SITE_PROFILE,
    SOCIAL,
    TRACKED_QUESTIONS,
)
from src.connected_apps.catalog import ACTIVE, LOCAL_SEO, SOURCES
from src.connected_apps.catalog import ANALYTICS as GA_TOOLKIT
from src.connected_apps.catalog import BUSINESS_PROFILE as GBP_TOOLKIT
from src.connected_apps.catalog import SEARCH_CONSOLE as GSC_TOOLKIT
from src.connected_apps.catalog import SOCIAL as SOCIAL_GROUP

Ready = Callable[[AsyncSession, list[str]], Awaitable[set[str]]]

LINKED = """exists(select 1 from connected_app c where c.site_id = s.id
                  and c.desk = :desk and c.status = :active {toolkit})"""


async def matching(db: AsyncSession, sql: str, site_ids: list[str], **params: Any) -> set[str]:
    if not site_ids:
        return set()
    rows = await db.execute(text(sql), {"sites": site_ids, **params})
    return {r[0] for r in rows}


def linked(with_toolkit: bool) -> str:
    return LINKED.format(toolkit="and c.toolkit = :toolkit" if with_toolkit else "")


async def search_console_data(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        f"""
        select s.id from site s
        where s.id = any(:sites) and {linked(True)}
          and exists(select 1 from site_search_daily d where d.site_id = s.id)
        """,
        site_ids,
        desk=SOURCES.name,
        toolkit=GSC_TOOLKIT,
        active=ACTIVE,
    )


async def analytics_data(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        f"""
        select s.id from site s
        where s.id = any(:sites) and {linked(True)}
          and coalesce(s.ga_property, '') <> ''
          and exists(select 1 from site_traffic_totals_daily t where t.site_id = s.id)
        """,
        site_ids,
        desk=SOURCES.name,
        toolkit=GA_TOOLKIT,
        active=ACTIVE,
    )


async def business_profile(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        f"""
        select s.id from site s
        where s.id = any(:sites) and {linked(True)}
          and exists(select 1 from local_locations l where l.site_id = s.id)
        """,
        site_ids,
        desk=LOCAL_SEO.name,
        toolkit=GBP_TOOLKIT,
        active=ACTIVE,
    )


async def social_account(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        f"select s.id from site s where s.id = any(:sites) and {linked(False)}",
        site_ids,
        desk=SOCIAL_GROUP.name,
        active=ACTIVE,
    )


async def competitors(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db, "select distinct site_id from site_competitors where site_id = any(:sites)", site_ids
    )


async def pages(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db, "select distinct site_id from site_pages where site_id = any(:sites)", site_ids
    )


async def page_types(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        "select distinct site_id from site_page_llm_extraction"
        " where site_id = any(:sites) and page_type is not null",
        site_ids,
    )


async def page_embeddings(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        """
        select site_id from site_chunks where site_id = any(:sites)
        group by site_id
        having count(embedding) > 0 and count(*) filter (where embedding is null) = 0
        """,
        site_ids,
    )


async def site_profile(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        r"select id from site where id = any(:sites) and coalesce(summary, '') ~ '\S'",
        site_ids,
    )


async def tracked_questions(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        "select distinct site_id from geo_query"
        " where site_id = any(:sites) and enabled and state = 'tracked'",
        site_ids,
    )


async def key_event_totals(db: AsyncSession, site_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not site_ids:
        return {}
    rows = await db.execute(
        text(
            """
            with last as (
                select site_id, max(day) as d from site_traffic_totals_daily
                where site_id = any(:sites) group by site_id
            )
            select t.site_id,
                   sum(t.key_events) filter (where t.day > l.d - 7) as ke_now,
                   sum(t.sessions) filter (where t.day > l.d - 7) as s_now,
                   sum(t.key_events) filter (where t.day <= l.d - 7 and t.day > l.d - 35)
                       as ke_before,
                   sum(t.sessions) filter (where t.day <= l.d - 7 and t.day > l.d - 35)
                       as s_before
            from site_traffic_totals_daily t join last l on l.site_id = t.site_id
            where t.day > l.d - 35
            group by t.site_id
            """
        ),
        {"sites": site_ids},
    )
    return {r["site_id"]: dict(r) for r in rows.mappings()}


def enough_key_events(totals: dict[str, Any] | None) -> bool:
    return bool(totals and totals["ke_before"] and totals["s_before"] and totals["s_now"])


async def key_events(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return {
        site for site, t in (await key_event_totals(db, site_ids)).items() if enough_key_events(t)
    }


async def daily_data(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        """
        select distinct site_id from site_traffic_totals_daily where site_id = any(:sites)
        union
        select distinct site_id from site_search_page_daily where site_id = any(:sites)
        """,
        site_ids,
    )


async def history(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db,
        """
        select site_id from site_traffic_totals_daily where site_id = any(:sites)
        group by site_id having count(*) >= :days
        union
        select site_id from site_search_page_daily where site_id = any(:sites)
        group by site_id having count(distinct day) >= :days
        """,
        site_ids,
        days=HISTORY_DAYS,
    )


async def competitor_backlinks(db: AsyncSession, site_ids: list[str]) -> set[str]:
    return await matching(
        db, "select distinct site_id from site_backlinks where site_id = any(:sites)", site_ids
    )


READY: dict[str, Ready] = {
    SEARCH_CONSOLE: search_console_data,
    ANALYTICS: analytics_data,
    BUSINESS_PROFILE: business_profile,
    SOCIAL: social_account,
    COMPETITORS: competitors,
    PAGES: pages,
    PAGE_TYPES: page_types,
    PAGE_EMBEDDINGS: page_embeddings,
    SITE_PROFILE: site_profile,
    TRACKED_QUESTIONS: tracked_questions,
    KEY_EVENTS: key_events,
    DAILY_DATA: daily_data,
    HISTORY: history,
    COMPETITOR_BACKLINKS: competitor_backlinks,
}


async def has_input(db: AsyncSession, site_id: str, name: str) -> bool:
    return site_id in await READY[name](db, [site_id])


async def present_inputs(
    db: AsyncSession, wanted_by_site: dict[str, set[str]]
) -> dict[str, set[str]]:
    present: dict[str, set[str]] = {site: set() for site in wanted_by_site}
    for name in sorted({n for w in wanted_by_site.values() for n in w if n in READY}):
        asking = [site for site, w in wanted_by_site.items() if name in w]
        for site in await READY[name](db, asking):
            present[site].add(name)
    return present
