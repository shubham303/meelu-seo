import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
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
    NO_COMPETITOR_BACKLINKS,
    NO_CREDITS,
    NO_DAILY_DATA,
    NO_PAGE_EMBEDDINGS,
    NO_PAGE_TYPES,
    NO_PAGES,
    NO_SIGNUP_EVENT,
    NO_SITE_PROFILE,
    NO_TRACKED_QUESTIONS,
    NOT_ENOUGH_HISTORY,
    NOTHING_NEW,
    PAGE_EMBEDDINGS,
    PAGE_TYPES,
    PAGES,
    SEARCH_CONSOLE,
    SITE_PROFILE,
    SOCIAL,
)
from src.agent_schedule.waiting.inputs import enough_key_events, has_input, key_event_totals
from src.connected_apps.catalog import ACTIVE, LOCAL_SEO, SOURCES
from src.connected_apps.catalog import ANALYTICS as GA_TOOLKIT
from src.connected_apps.catalog import BUSINESS_PROFILE as GBP_TOOLKIT
from src.connected_apps.catalog import SEARCH_CONSOLE as GSC_TOOLKIT
from src.connected_apps.catalog import SOCIAL as SOCIAL_GROUP
from src.core.logging import get_logger
from src.local_seo.service import SYNC_FRESH_FOR, local_seo_service
from src.providers.errors import NoCreditsError, ProviderError
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.providers.seo_data.shape import own_domain
from src.seo.keyword_clusters.schemas import KeywordFacts, normalize_keyword
from src.seo.keyword_clusters.service import keyword_facts
from src.seo.market import markets
from src.site_structure.constants import (
    CONVERSION_BROAD_TYPES,
    CTA_ANCHOR,
    CTA_PATH,
    PILLAR_MIN_SIZE,
)
from src.site_structure.links.repository import REPEATED_BODY_LINKS
from src.site_structure.links.service import parent_of, path_of
from src.site_structure.pipeline.ranking import is_home
from src.technical_seo.service import technical_seo_service

log = get_logger()


@dataclass(frozen=True)
class CheckContext:
    user_id: str
    site_id: str
    domain: str
    since: datetime | None


@dataclass(frozen=True)
class CheckResult:
    work: bool
    context: str = ""
    reason: str = NOTHING_NEW
    summary: str | None = None
    limited_writes: dict[str, tuple[str, frozenset[str]]] = field(default_factory=dict)


Check = Callable[[AsyncSession, CheckContext], Awaitable[CheckResult]]

NO_WORK = CheckResult(work=False)
GROWTH_TABLES = frozenset(
    {
        "site_search_daily",
        "site_search_page_daily",
        "site_traffic_totals_daily",
        "site_traffic_channels_daily",
        "site_traffic_landing_daily",
        "site_page_versions",
        "local_profile_changes",
        "site_competitors",
        "site_backlinks",
        "geo_check",
    }
)
REPLY_TOOL = "reply_to_review"
PAGE_PATH = (
    "coalesce(nullif(split_part(regexp_replace({col}, '^https?://[^/]+', ''), '?', 1), ''), '/')"
)
SECTION = "case when {p} ~ '^/[^/]+/.' then split_part({p}, '/', 2) else '' end".replace(
    "{p}", PAGE_PATH
)
LIVE_PAGE = """sp.status = 200 and sp.redirect_to is null and not sp.blocked_by_robots
          and coalesce(sp.robots_directives, '') not ilike '%noindex%'
          and coalesce(sp.x_robots_tag, '') not ilike '%noindex%'"""
SUGGESTED_WITHIN = "60 days"
NOT_SUGGESTED_TO = f"""not exists (
              select 1 from link_suggestions l
              where l.site_id = :site and l.to_page_id = sp.id
                and l.created_at > now() - interval '{SUGGESTED_WITHIN}'
          )"""
NOT_TARGET_TYPES = "('utility', 'legal')"
WITHOUT_PAGE_TYPES = CheckResult(work=False, reason=NO_PAGE_TYPES)
WITHOUT_PAGES = CheckResult(work=False, reason=NO_PAGES)
LINK_TARGETS = 10
MENTION_TARGETS = 15
BURIED_DEPTH = 4
STRIKING_IMPRESSIONS = 50
STRONG_SOURCE_INLINKS = 3
FEW_INLINKS = 5
NEW_PAGE_DAYS = 60
NEW_PAGE_INLINKS = 2
OLDER_BY = "7 days"
CLEANUP_SAMPLE = 10
OVERLINK_BASE_LINKS = 10
OVERLINK_WORDS_PER_LINK = 100
SAME_TARGET_LINKS = 3
CONVERSION_TYPES = "(" + ", ".join(f"'{t}'" for t in sorted(CONVERSION_BROAD_TYPES)) + ")"
PILLAR_GROUPS = 10
SHARED_QUERY_IMPRESSIONS = 100


async def rows(db: AsyncSession, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(r) for r in (await db.execute(text(sql), params)).mappings()]


async def scalar(db: AsyncSession, sql: str, **params: Any) -> Any:
    return (await db.execute(text(sql), params)).scalar()


async def grew_since(db: AsyncSession, table: str, site_id: str, since: datetime | None) -> bool:
    assert table in GROWTH_TABLES
    if since is None:
        return True
    return bool(
        await scalar(
            db,
            f"select exists(select 1 from {table} where site_id = :site and created_at > :since)",
            site=site_id,
            since=since,
        )
    )


async def has_rows(db: AsyncSession, table: str, site_id: str) -> bool:
    assert table in GROWTH_TABLES
    return bool(
        await scalar(
            db, f"select exists(select 1 from {table} where site_id = :site)", site=site_id
        )
    )


def pct(now: float, before: float) -> str:
    if not before:
        return "new"
    change = (now - before) / before * 100
    return f"{change:+.0f}%"


def lines(title: str, items: Iterable[str]) -> str:
    return "\n".join([title, *items])


async def connections(db: AsyncSession, site_id: str) -> set[str]:
    linked = {
        (r["desk"], r["toolkit"])
        for r in await rows(
            db,
            "select desk, toolkit from connected_app where site_id = :site and status = :active",
            site=site_id,
            active=ACTIVE,
        )
    }
    facts = (
        await rows(
            db,
            """
            select s.ga_property is not null and s.ga_property <> '' as ga_property,
                   exists(select 1 from site_competitors c where c.site_id = s.id) as competitors,
                   exists(select 1 from local_locations l where l.site_id = s.id) as location
            from site s where s.id = :site
            """,
            site=site_id,
        )
    )[0]
    found: set[str] = set()
    if (SOURCES.name, GSC_TOOLKIT) in linked:
        found.add(SEARCH_CONSOLE)
    if (SOURCES.name, GA_TOOLKIT) in linked and facts["ga_property"]:
        found.add(ANALYTICS)
    if (LOCAL_SEO.name, GBP_TOOLKIT) in linked and facts["location"]:
        found.add(BUSINESS_PROFILE)
    if any(desk == SOCIAL_GROUP.name for desk, _ in linked):
        found.add(SOCIAL)
    if facts["competitors"]:
        found.add(COMPETITORS)
    return found


async def striking_distance(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_daily", ctx.site_id, ctx.since):
        return NO_WORK
    found = await rows(
        db,
        """
        with last as (select max(day) as d from site_search_daily where site_id = :site),
        recent as (
            select s.query, s.page, s.impressions, s.clicks, s.position
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - 28
        ),
        q as (
            select query, sum(impressions) as imp, sum(clicks) as clk,
                   sum(position * impressions) / nullif(sum(impressions), 0) as pos
            from recent group by query
        ),
        p as (
            select query, page,
                   row_number() over (partition by query order by sum(impressions) desc) as rn
            from recent group by query, page
        )
        select q.query, q.imp, q.clk, round(q.pos::numeric, 1) as pos,
               (select page from p where p.query = q.query and p.rn = 1) as top_page,
               (select array_agg(page order by rn) from p
                 where p.query = q.query and p.rn between 2 and 4) as others
        from q
        where q.pos between 8 and 20 and q.imp >= 100
          and not exists (
              select 1 from seo_suggestions s
              where s.site_id = :site and lower(s.keyword) = lower(q.query)
          )
        order by q.imp * (q.pos - 5) desc
        limit 15
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    try:
        measured = await keyword_measures(db, ctx, [r["query"] for r in found])
    except NoCreditsError:
        return CheckResult(work=False, reason=NO_CREDITS)
    return CheckResult(
        work=True,
        context=lines(
            "Searches close to page one (last 28 days of Search Console):",
            [
                f'- "{r["query"]}" · position {r["pos"]} · {r["imp"]} impressions · {r["clk"]} clicks'
                f" · {measure_line(measured.get(normalize_keyword(r['query'])))}"
                f" · ranking page {r['top_page']}"
                + (f" · also showing: {', '.join(r['others'])}" if r["others"] else "")
                for r in found
            ],
        ),
    )


def measure_line(facts: KeywordFacts | None) -> str:
    if facts is None:
        return "monthly searches and difficulty unknown"
    volume = facts.clickstream_volume if facts.clickstream_volume is not None else "?"
    difficulty = facts.difficulty if facts.difficulty is not None else "?"
    return f"{volume} searches a month · keyword difficulty {difficulty}/100"


async def keyword_measures(
    db: AsyncSession, ctx: CheckContext, keywords: list[str]
) -> dict[str, KeywordFacts]:
    site = (
        await rows(db, "select markets, language from site where id = :site", site=ctx.site_id)
    )[0]
    try:
        market = markets(site["markets"] or [], site.get("language"))[0]
        items = await seo_data.keyword_overview(
            Caller(user_id=ctx.user_id, site_id=ctx.site_id), keywords, market
        )
    except NoCreditsError:
        raise
    except (ProviderError, ValueError) as exc:
        log.warning("keyword_measures.failed", site_id=ctx.site_id, error=str(exc))
        return {}
    facts = [keyword_facts(i) for i in items if i and i.get("keyword")]
    return {f.keyword: f for f in facts}


async def low_ctr_titles(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_page_daily", ctx.site_id, ctx.since):
        return NO_WORK
    found = await rows(
        db,
        """
        with last as (select max(day) as d from site_search_page_daily where site_id = :site),
        pg as (
            select s.page, sum(s.impressions) as imp, sum(s.clicks) as clk,
                   sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) as pos
            from site_search_page_daily s, last
            where s.site_id = :site and s.day > last.d - 28
            group by s.page
        )
        select pg.page, pg.imp, pg.clk, round(pg.pos::numeric, 1) as pos,
               sp.title, sp.meta_description,
               (select string_agg(query, ' | ') from (
                   select query from site_search_daily d
                   where d.site_id = :site and d.page = pg.page
                   group by query order by sum(impressions) desc limit 5) top) as queries
        from pg
        join site_pages sp on sp.site_id = :site and sp.url = pg.page
        where pg.pos <= 5 and pg.imp >= 200
          and pg.clk::float / pg.imp < 0.5 * (case
              when pg.pos < 1.5 then 0.28 when pg.pos < 2.5 then 0.15
              when pg.pos < 3.5 then 0.10 when pg.pos < 4.5 then 0.07 else 0.05 end)
          and not exists (
              select 1 from site_page_versions v
              where v.site_id = :site and v.page_id = sp.id and 'title' = any(v.changed_fields)
                and v.captured_at > now() - interval '30 days'
          )
          and not exists (
              select 1 from seo_suggestions s
              where s.site_id = :site and pg.page = any(s.urls)
                and s.created_at > now() - interval '90 days'
          )
        order by pg.imp desc
        limit 10
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages in the top 5 with a low click rate (last 28 days):",
            [
                f"- {r['page']} · position {r['pos']} · {r['imp']} impressions · {r['clk']} clicks"
                f" ({r['clk'] / r['imp'] * 100:.1f}% click rate)\n"
                f"  title: {r['title'] or '(none)'}\n"
                f"  description: {r['meta_description'] or '(none)'}\n"
                f"  searches: {r['queries'] or '(none)'}"
                for r in found
            ],
        ),
    )


async def split_searches(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_daily", ctx.site_id, ctx.since):
        return NO_WORK
    found = await rows(
        db,
        """
        with last as (select max(day) as d from site_search_daily where site_id = :site),
        qp as (
            select s.query, s.page, sum(s.impressions) as imp,
                   sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) as pos
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - 28
            group by s.query, s.page
        ),
        shares as (
            select query, page, imp, pos, imp::float / sum(imp) over (partition by query) as share,
                   sum(imp) over (partition by query) as total
            from qp
        ),
        split as (
            select query, max(total) as total,
                   array_agg(page order by imp desc) as urls,
                   array_agg(page || ' (' || round((share * 100)::numeric) || '% of impressions, position '
                             || round(pos::numeric, 1) || ')' order by imp desc) as pages
            from shares where share >= 0.15
            group by query having count(*) >= 2
        )
        select query, total, pages from split
        where total >= 100
          and not exists (
              select 1 from seo_suggestions s
              where s.site_id = :site and lower(s.keyword) = lower(split.query)
          )
          and not exists (
              select 1 from seo_suggestions s
              where s.site_id = :site and s.kind = 'fix_split' and s.state <> 'rejected'
                and cardinality(s.urls) >= 2 and s.urls @> split.urls[1:2]
          )
          and not exists (
              select 1 from pillar_page_suggestions pp
              join site_pages a on a.url = split.urls[1] and a.site_id = :site
              join site_pages b on b.url = split.urls[2] and b.site_id = :site
              where pp.site_id = :site and pp.state = 'review_approved'
                and pp.member_page_ids @> array[a.id, b.id]::varchar[]
          )
        order by total desc
        limit 8
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Searches split between pages (last 28 days):",
            [
                f'- "{r["query"]}" · {r["total"]} impressions\n'
                + "\n".join(f"  {p}" for p in r["pages"])
                for r in found
            ],
        ),
    )


async def fading_pages(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_page_daily", ctx.site_id, ctx.since):
        return NO_WORK
    found = await rows(
        db,
        """
        with last as (select max(day) as d from site_search_page_daily where site_id = :site),
        pg as (
            select s.page,
                   sum(s.clicks) filter (where s.day > last.d - 90) as now_clicks,
                   sum(s.clicks) filter (where s.day <= last.d - 90 and s.day > last.d - 180)
                       as before_clicks
            from site_search_page_daily s, last
            where s.site_id = :site and s.day > last.d - 180
            group by s.page
        )
        select page, coalesce(now_clicks, 0) as now_clicks, before_clicks from pg
        where before_clicks >= 100 and coalesce(now_clicks, 0) <= before_clicks * 0.7
          and not exists (
              select 1 from seo_suggestions s
              where s.site_id = :site and pg.page = any(s.urls)
                and s.created_at > now() - interval '90 days'
          )
        order by before_clicks - coalesce(now_clicks, 0) desc
        limit 6
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages losing Google clicks (last 90 days against the 90 days before):",
            [
                f"- {r['page']} · {r['now_clicks']} clicks now, {r['before_clicks']} before"
                f" ({pct(r['now_clicks'], r['before_clicks'])})"
                for r in found
            ],
        ),
    )


async def competitor_gaps(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    competitors = await rows(
        db,
        "select domain, domain_rank from site_competitors where site_id = :site order by domain",
        site=ctx.site_id,
    )
    if not competitors:
        return CheckResult(work=False, reason=f"needs_{COMPETITORS}")
    queries = await rows(
        db,
        """
        select query, sum(impressions) as imp from site_search_daily
        where site_id = :site and day > current_date - 90
        group by query order by imp desc limit 30
        """,
        site=ctx.site_id,
    )
    return CheckResult(
        work=True,
        context=lines(
            "Saved competitors:",
            [f"- {c['domain']}" for c in competitors],
        )
        + "\n\n"
        + lines(
            "Searches this site already shows for (top 30, last 90 days):",
            [f'- "{q["query"]}" · {q["imp"]} impressions' for q in queries] or ["- (none yet)"],
        ),
    )


async def site_audit(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    fresh = await rows(
        db,
        """
        select s.last_crawled_at,
               (select max(created_at) from site_audit_runs a where a.site_id = s.id) as audited_at,
               (select count(*) from site_pages p where p.site_id = s.id) as pages
        from site s where s.id = :site
        """,
        site=ctx.site_id,
    )
    facts = fresh[0]
    if not facts["pages"] or facts["last_crawled_at"] is None:
        return NO_WORK
    if facts["audited_at"] is not None and facts["audited_at"] >= facts["last_crawled_at"]:
        return NO_WORK
    run, _ = await technical_seo_service.audit(db, ctx.user_id, ctx.site_id, trigger="schedule")
    summary = await technical_seo_service.summary(db, ctx.site_id, run.id)
    problems = len(summary.open_site_issues) + len(summary.open_page_issues)
    return CheckResult(
        work=True,
        summary=f"Checked {facts['pages']:,} pages · {problems} problem{'' if problems == 1 else 's'}",
    )


async def structure_changed(db: AsyncSession, ctx: CheckContext, typed: bool = False) -> bool:
    if ctx.since is None or await grew_since(db, "site_page_versions", ctx.site_id, ctx.since):
        return True
    if not typed:
        return False
    return bool(
        await scalar(
            db,
            "select exists(select 1 from site_page_llm_extraction"
            " where site_id = :site and extracted_at > :since)",
            site=ctx.site_id,
            since=ctx.since,
        )
    )


def target_line(r: dict[str, Any]) -> str:
    return (
        f"- {r['url']} (page id {r['id']}) · {r['inlinks'] or 0} pages link to it"
        f" · title: {r['title'] or '(none)'} · H1: {r['h1'] or '(none)'}"
        f" · description: {r['meta'] or '(none)'}"
    )


def changed_since_line(since: datetime | None) -> str:
    if since is None:
        return "This is the first run, so every page counts as changed."
    return f"Pages changed since the last run, on {since.isoformat(timespec='minutes')}."


async def orphan_pages(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    if not await structure_changed(db, ctx):
        return NO_WORK
    found = await rows(
        db,
        f"""
        select sp.id, sp.url, sp.title, sp.h1[1] as h1, left(sp.meta_description, 200) as meta,
               sp.inlinks, sp.depth
        from site_pages sp
        left join site_page_llm_extraction x on x.page_id = sp.id
        where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
          and {PAGE_PATH.format(col="sp.url")} <> '/'
          and coalesce(x.page_type, '') not in {NOT_TARGET_TYPES}
          and (sp.inlinks = 0 or sp.depth >= {BURIED_DEPTH})
          and {NOT_SUGGESTED_TO}
        order by sp.inlinks asc, sp.depth desc nulls first, sp.url
        limit {LINK_TARGETS}
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages nothing links to, or buried 4 or more clicks deep:",
            [
                target_line(r)
                + (
                    f" · {r['depth']} clicks from the home page"
                    if r["depth"] is not None
                    else " · not reachable from the home page"
                )
                for r in found
            ],
        ),
    )


async def unlinked_mentions(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGE_TYPES):
        return WITHOUT_PAGE_TYPES
    if not await structure_changed(db, ctx, typed=True):
        return NO_WORK
    found = await rows(
        db,
        f"""
        with last as (select max(day) as d from site_search_daily where site_id = :site),
        qp as (
            select s.page, s.query, sum(s.impressions) as imp,
                   sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) as pos
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - 28
            group by s.page, s.query
            having sum(s.impressions) >= {STRIKING_IMPRESSIONS}
        ),
        near as (
            select page, sum(imp) as imp,
                   (array_agg(query || ' (position ' || round(pos::numeric, 1) || ')'
                              order by imp desc))[1:3] as queries
            from qp where pos between 8 and 15
            group by page
        )
        select sp.id, sp.url, sp.title, sp.h1[1] as h1, left(sp.meta_description, 200) as meta,
               sp.inlinks, x.page_type, n.queries, coalesce(n.imp, 0) as imp
        from site_pages sp
        left join site_page_llm_extraction x on x.page_id = sp.id
        left join near n on n.page = sp.url
        where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
          and {PAGE_PATH.format(col="sp.url")} <> '/'
          and (x.page_type in ('money', 'hub') or n.page is not null)
          and {NOT_SUGGESTED_TO}
        order by coalesce(n.imp, 0) desc, sp.inlinks asc, sp.url
        limit {MENTION_TARGETS}
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages whose subject other passages may already name:",
            [
                target_line(r)
                + f" · type: {r['page_type'] or 'not classified'}"
                + (
                    f" · close to page one for: {', '.join(r['queries'])}"
                    f" ({r['imp']} impressions in 28 days)"
                    if r["queries"]
                    else ""
                )
                for r in found
            ],
        ),
    )


async def money_links(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGE_TYPES):
        return WITHOUT_PAGE_TYPES
    if not await structure_changed(db, ctx, typed=True):
        return NO_WORK
    sources = await scalar(
        db,
        f"""
        select count(*) from site_pages sp
        join site_page_llm_extraction x on x.page_id = sp.id
        where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
          and x.page_type in ('informational', 'hub')
          and sp.inlinks >= {STRONG_SOURCE_INLINKS}
        """,
        site=ctx.site_id,
    )
    if not sources:
        return NO_WORK
    found = await rows(
        db,
        f"""
        with med as (
            select percentile_cont(0.5) within group (order by sp.link_score) as v
            from site_pages sp
            where sp.site_id = :site and {LIVE_PAGE} and sp.link_score is not null
        )
        select sp.id, sp.url, sp.title, sp.h1[1] as h1, left(sp.meta_description, 200) as meta,
               sp.inlinks, sp.link_score
        from site_pages sp
        join site_page_llm_extraction x on x.page_id = sp.id
        cross join med
        where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
          and {PAGE_PATH.format(col="sp.url")} <> '/'
          and x.page_type = 'money'
          and (sp.inlinks < {FEW_INLINKS} or sp.link_score < med.v)
          and {NOT_SUGGESTED_TO}
        order by sp.inlinks asc, sp.link_score asc nulls first, sp.url
        limit {LINK_TARGETS}
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Money pages with few internal links:",
            [
                target_line(r)
                + (f" · link score {r['link_score']:.2f}" if r["link_score"] is not None else "")
                for r in found
            ],
        )
        + f"\n\n{sources} informational and hub pages with {STRONG_SOURCE_INLINKS} or more"
        " inlinks can send links.",
    )


async def new_pages(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    if not await structure_changed(db, ctx):
        return NO_WORK
    found = await rows(
        db,
        f"""
        with first as (select min(created_at) as at from site_pages where site_id = :site),
        pages as (
            select sp.*, {SECTION.format(col="sp.url")} as section
            from site_pages sp where sp.site_id = :site
        )
        select sp.id, sp.url, sp.title, sp.h1[1] as h1, left(sp.meta_description, 200) as meta,
               sp.inlinks, sp.created_at::date as seen, sp.section,
               (select count(*) from pages o
                 where o.section = sp.section and o.id <> sp.id
                   and o.created_at < sp.created_at - interval '{OLDER_BY}'
                   and {LIVE_PAGE.replace("sp.", "o.")}) as older
        from pages sp
        left join site_page_llm_extraction x on x.page_id = sp.id
        cross join first
        where {LIVE_PAGE} and not sp.shallow
          and {PAGE_PATH.format(col="sp.url")} <> '/'
          and sp.created_at > now() - interval '{NEW_PAGE_DAYS} days'
          and sp.created_at > first.at + interval '1 day'
          and sp.inlinks < {NEW_PAGE_INLINKS}
          and coalesce(x.page_type, '') not in {NOT_TARGET_TYPES}
          and {NOT_SUGGESTED_TO}
        order by sp.created_at desc, sp.url
        limit {LINK_TARGETS}
        """,
        site=ctx.site_id,
    )
    found = [r for r in found if r["older"]]
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            f"Pages first seen in the last {NEW_PAGE_DAYS} days with fewer than"
            f" {NEW_PAGE_INLINKS} internal links:",
            [
                target_line(r) + f" · first seen {r['seen']} · section "
                f"{'/' + r['section'] if r['section'] else 'root'} ({r['older']} older pages)"
                for r in found
            ],
        ),
    )


def skeleton_edges(pages: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    home = next((p for p in pages if is_home(p["url"])), None)
    hubs = [p for p in pages if p["page_type"] == "hub" and p is not home]
    utilities = [p for p in pages if p["page_type"] == "utility" and p is not home]
    edges: dict[tuple[str, str], str] = {}
    if home is not None:
        for page in utilities:
            edges.setdefault((home["id"], page["id"]), f"home → {page['url']}")
            edges.setdefault((page["id"], home["id"]), f"{page['url']} → home")
    by_path = {path_of(h["url"]): h for h in hubs}
    for path, hub in by_path.items():
        parent = by_path.get(parent_of(path))
        if parent is not None and parent is not hub:
            edges.setdefault((parent["id"], hub["id"]), f"{parent['url']} → {hub['url']}")
            edges.setdefault((hub["id"], parent["id"]), f"{hub['url']} → {parent['url']}")
    return edges


async def site_skeleton(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGE_TYPES):
        return WITHOUT_PAGE_TYPES
    if not await structure_changed(db, ctx, typed=True):
        return NO_WORK
    pages = await rows(
        db,
        f"""
        select sp.id, sp.url, x.page_type
        from site_pages sp
        left join site_page_llm_extraction x on x.page_id = sp.id
        where sp.site_id = :site and sp.status between 200 and 299 and sp.redirect_to is null
          and not sp.blocked_by_robots
          and ({PAGE_PATH.format(col="sp.url")} = '/' or x.page_type in ('hub', 'utility'))
        order by sp.url
        """,
        site=ctx.site_id,
    )
    edges = skeleton_edges(pages)
    if not edges:
        return NO_WORK
    ids = list({p["id"] for p in pages})
    taken = {
        (r["a"], r["b"])
        for r in await rows(
            db,
            """
            select src_page_id as a, dst_page_id as b from site_page_links
            where site_id = :site and src_page_id = any(:ids)
            union
            select from_page_id, to_page_id from link_suggestions
            where site_id = :site and action = 'create' and from_page_id = any(:ids)
            """,
            site=ctx.site_id,
            ids=ids,
        )
    }
    missing = [why for edge, why in edges.items() if edge not in taken]
    if not missing:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            f"Links the URL structure implies that the site does not have ({len(missing)}):",
            [f"- {why}" for why in missing[:LINK_TARGETS]]
            + (
                [f"- and {len(missing) - LINK_TARGETS} more"] if len(missing) > LINK_TARGETS else []
            ),
        ),
    )


def link_room_sql(words: str) -> str:
    return f"({OVERLINK_BASE_LINKS} + coalesce({words}, 0) / {OVERLINK_WORDS_PER_LINK})"


async def link_cleanup(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    if not await structure_changed(db, ctx):
        return NO_WORK
    editorial = f"""
        select l.src_page_id, l.dst_page_id, l.count
        from site_page_links l
        join site_pages d on d.id = l.dst_page_id
        left join site_page_llm_extraction dx on dx.page_id = l.dst_page_id
        where l.site_id = :site and l.region = 'body'
          and not (lower(coalesce(l.anchor, '')) ~ :cta_anchor
                   or lower({PAGE_PATH.format(col="d.url")}) ~ :cta_path
                   or coalesce(dx.broad_page_type, '') in {CONVERSION_TYPES})
          and (l.src_page_id, l.dst_page_id) not in (
              select r.src_page_id, r.dst_page_id from ({REPEATED_BODY_LINKS}) r
          )
    """
    overlinked = await rows(
        db,
        f"""
        with editorial as ({editorial}),
        body as (
            select src_page_id, count(*) as links from editorial group by src_page_id
        )
        select sp.id, sp.url, b.links, coalesce(sp.word_count, 0) as words,
               {link_room_sql("sp.word_count")} as room
        from body b
        join site_pages sp on sp.id = b.src_page_id
        left join site_page_llm_extraction x on x.page_id = sp.id
        where {LIVE_PAGE} and {PAGE_PATH.format(col="sp.url")} <> '/'
          and coalesce(x.page_type, '') <> 'hub'
          and coalesce(x.broad_page_type, '') not in ('content_listing', 'product_listing')
          and b.links > {link_room_sql("sp.word_count")}
          and not exists (
              select 1 from link_suggestions x
              where x.site_id = :site and x.action = 'delete' and x.from_page_id = sp.id
                and x.created_at > now() - interval '{SUGGESTED_WITHIN}'
          )
        order by b.links - {link_room_sql("sp.word_count")} desc, sp.url
        limit {CLEANUP_SAMPLE}
        """,
        site=ctx.site_id,
        cta_anchor=CTA_ANCHOR,
        cta_path=CTA_PATH,
    )
    repeated = await rows(
        db,
        f"""
        with editorial as ({editorial})
        select s.id as src_page_id, s.url as source, d.id as dst_page_id, d.url as target, e.count
        from editorial e
        join site_pages s on s.id = e.src_page_id
        join site_pages d on d.id = e.dst_page_id
        where e.count >= {SAME_TARGET_LINKS} and {LIVE_PAGE.replace("sp.", "s.")}
          and not exists (
              select 1 from link_suggestions x
              where x.site_id = :site and x.action = 'delete'
                and x.from_page_id = e.src_page_id and x.to_page_id = e.dst_page_id
          )
        order by e.count desc, s.url
        limit {CLEANUP_SAMPLE}
        """,
        site=ctx.site_id,
        cta_anchor=CTA_ANCHOR,
        cta_path=CTA_PATH,
    )
    changed = await scalar(
        db,
        f"""
        select count(distinct sp.id) from site_pages sp
        join site_page_links l on l.src_page_id = sp.id and l.region = 'body'
        where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
          and (cast(:since as timestamptz) is null
               or sp.content_changed_at > cast(:since as timestamptz))
        """,
        site=ctx.site_id,
        since=ctx.since,
    )
    if not overlinked and not repeated and not changed:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages whose main text carries far more links than its length supports, not counting "
            "calls to action or links repeated across their section:",
            [
                f"- {r['url']} (page id {r['id']}) has {r['links']} links in about"
                f" {r['words']} words; a page that long reads comfortably with up to {r['room']}."
                for r in overlinked
            ]
            or ["- none"],
        )
        + "\n\n"
        + lines(
            f"Pages that link to the same page {SAME_TARGET_LINKS} or more times in their main text:",
            [
                f"- {r['source']} (page id {r['src_page_id']}) links to {r['target']}"
                f" (page id {r['dst_page_id']}) {r['count']} times."
                for r in repeated
            ]
            or ["- none"],
        )
        + "\n\n"
        + lines(
            "Links that may not fit the passage they sit in:",
            [
                f"- {changed_since_line(ctx.since)} {changed or 0} pages with links in their main text changed."
            ],
        ),
    )


async def combined(db: AsyncSession, ctx: CheckContext, *checks: Check) -> CheckResult:
    results = [await check(db, ctx) for check in checks]
    working = [r for r in results if r.work]
    if working:
        return CheckResult(work=True, context="\n\n".join(r.context for r in working))
    return next((r for r in results if r.reason != NOTHING_NEW), NO_WORK)


async def pages_need_links(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    return await combined(db, ctx, orphan_pages, new_pages)


async def key_page_links(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    return await combined(db, ctx, unlinked_mentions, money_links)


async def link_hygiene(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    return await combined(db, ctx, site_skeleton, link_cleanup)


async def pillar_pages(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    if not await structure_changed(db, ctx, typed=True):
        return NO_WORK
    embedded = await scalar(
        db,
        "select count(distinct page_id) from site_chunks"
        " where site_id = :site and embedding is not null",
        site=ctx.site_id,
    )
    folders = await rows(
        db,
        f"""
        with live as (
            select {PAGE_PATH.format(col="sp.url")} as path from site_pages sp
            where sp.site_id = :site and {LIVE_PAGE}
        ),
        parents as (
            select regexp_replace(rtrim(path, '/'), '/[^/]+$', '') as folder, count(*) as pages
            from live where path <> '/'
            group by 1
        )
        select folder, pages from parents
        where folder <> '' and pages >= {PILLAR_MIN_SIZE}
          and not exists (
              select 1 from live where rtrim(live.path, '/') = parents.folder
          )
          and not exists (
              select 1 from pillar_page_suggestions p
              where p.site_id = :site and lower(p.topic) = lower(parents.folder)
          )
        order by pages desc, folder
        limit {PILLAR_GROUPS}
        """,
        site=ctx.site_id,
    )
    searches = await rows(
        db,
        f"""
        with last as (select max(day) as d from site_search_daily where site_id = :site),
        qp as (
            select s.query, s.page, sum(s.impressions) as imp,
                   sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) as pos
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - 90
            group by s.query, s.page
        )
        select query, count(*) as pages, sum(imp) as imp, round(min(pos)::numeric, 1) as best
        from qp
        group by query
        having count(*) >= 3 and min(pos) > 8 and sum(imp) >= {SHARED_QUERY_IMPRESSIONS}
           and not exists (
               select 1 from pillar_page_suggestions p
               where p.site_id = :site and lower(p.topic) = lower(qp.query)
           )
           and not exists (
               select 1 from seo_suggestions s
               where s.site_id = :site and s.kind = 'fix_split' and s.state <> 'rejected'
                 and lower(s.keyword) = lower(qp.query)
           )
        order by sum(imp) desc, query
        limit {PILLAR_GROUPS}
        """,
        site=ctx.site_id,
    )
    clusters = (embedded or 0) >= 2 * PILLAR_MIN_SIZE
    if not clusters and not folders and not searches:
        return NO_WORK
    connected = await has_rows(db, "site_search_daily", ctx.site_id)
    return CheckResult(
        work=True,
        context=lines(
            "Pages with embeddings for grouping by meaning:",
            [
                f"- {embedded or 0} pages"
                + ("" if clusters else ", too few to group by meaning; skip that part")
            ],
        )
        + "\n\n"
        + lines(
            f"URL folders with {PILLAR_MIN_SIZE} or more live pages and no page at the folder:",
            [f"- {r['folder']}/ · {r['pages']} pages" for r in folders] or ["- none"],
        )
        + "\n\n"
        + lines(
            "Searches spread over 3 or more pages, none ranking better than 8 (last 90 days):",
            [
                f'- "{r["query"]}" · {r["pages"]} pages · {r["imp"]} impressions'
                f" · best position {r['best']}"
                for r in searches
            ]
            or [
                "- none"
                if connected
                else "- Search Console is not connected, so skip the shared-searches part"
            ],
        ),
    )


async def what_changed(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, DAILY_DATA):
        return CheckResult(work=False, reason=NO_DAILY_DATA)
    if not (
        await grew_since(db, "site_traffic_totals_daily", ctx.site_id, ctx.since)
        or await grew_since(db, "site_search_page_daily", ctx.site_id, ctx.since)
    ):
        return NO_WORK
    series = await rows(
        db,
        """
        with t as (
            select 'visits' as metric, day, sessions::float as v
            from site_traffic_totals_daily where site_id = :site
            union all
            select 'Google clicks', day, sum(clicks)::float
            from site_search_page_daily where site_id = :site group by day
        ),
        last as (select metric, max(day) as d from t group by metric)
        select t.metric,
               avg(v) filter (where t.day > last.d - 7) as recent,
               avg(v) filter (where t.day <= last.d - 7 and t.day > last.d - 35) as baseline,
               min(t.day) filter (where t.day > last.d - 7) as from_day,
               max(t.day) as to_day
        from t join last using (metric)
        where t.day > last.d - 35
        group by t.metric
        """,
        site=ctx.site_id,
    )
    changes = [
        r
        for r in series
        if r["baseline"]
        and r["baseline"] >= 10
        and r["recent"] is not None
        and abs(r["recent"] - r["baseline"]) / r["baseline"] >= 0.2
    ]
    if not changes:
        return NO_WORK
    edits = await rows(
        db,
        """
        select url, array_to_string(changed_fields, ', ') as fields, captured_at::date as day
        from site_page_versions
        where site_id = :site and captured_at > now() - interval '14 days'
          and not ('new' = any(changed_fields))
        order by captured_at desc limit 15
        """,
        site=ctx.site_id,
    )
    return CheckResult(
        work=True,
        context=lines(
            "Changes in the last 7 days against the 4 weeks before (daily averages):",
            [
                f"- {r['metric']}: {r['recent']:.0f} a day from {r['from_day']} to {r['to_day']},"
                f" against {r['baseline']:.0f} a day before ({pct(r['recent'], r['baseline'])})"
                for r in changes
            ],
        )
        + "\n\n"
        + lines(
            "Pages that changed on the site in the last 14 days:",
            [f"- {e['day']} · {e['url']} · changed: {e['fields']}" for e in edits] or ["- none"],
        ),
    )


async def funnel_watch(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_traffic_totals_daily", ctx.site_id, ctx.since):
        return NO_WORK
    t = (await key_event_totals(db, [ctx.site_id])).get(ctx.site_id)
    if t is None or not enough_key_events(t):
        return CheckResult(work=False, reason=NO_SIGNUP_EVENT)
    rate_now = (t["ke_now"] or 0) / t["s_now"]
    rate_before = t["ke_before"] / t["s_before"]
    devices = await rows(
        db,
        """
        with last as (select max(day) as d from site_traffic_tech_daily where site_id = :site),
        d as (
            select device_category,
                   sum(sessions) filter (where day > last.d - 7) / 7.0 as now_daily,
                   sum(sessions) filter (where day <= last.d - 7 and day > last.d - 35) / 28.0
                       as before_daily
            from site_traffic_tech_daily, last
            where site_id = :site and day > last.d - 35
            group by device_category
        )
        select device_category, now_daily, before_daily from d
        where before_daily >= 5 and coalesce(now_daily, 0) <= before_daily * 0.7
        """,
        site=ctx.site_id,
    )
    if rate_now > rate_before * 0.7 and not devices:
        return NO_WORK
    items = [
        (
            f"- key events per visit: {rate_now * 100:.2f}% in the last 7 days against"
            f" {rate_before * 100:.2f}% in the 4 weeks before ({pct(rate_now, rate_before)})"
        )
    ]
    items += [
        f"- {d['device_category']} visits: {d['now_daily'] or 0:.0f} a day against"
        f" {d['before_daily']:.0f} before ({pct(d['now_daily'] or 0, d['before_daily'])})"
        for d in devices
    ]
    return CheckResult(work=True, context=lines("Possible funnel breaks:", items))


async def page_change_impact(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    found = await rows(
        db,
        f"""
        with changed as (
            select distinct on (v.page_id) v.page_id, v.url, v.captured_at,
                   array_to_string(v.changed_fields, ', ') as fields
            from site_page_versions v
            where v.site_id = :site and v.page_id is not null
              and v.captured_at between now() - interval '35 days' and now() - interval '21 days'
              and v.changed_fields && array['title','meta_description','h1','headings','body']
              and not (v.changed_fields && array['new','removed','returned'])
              and (cast(:since as timestamptz) is null or v.created_at > cast(:since as timestamptz) - interval '14 days')
            order by v.page_id, v.captured_at desc
        )
        select c.url, c.captured_at::date as day, c.fields,
               coalesce((select sum(clicks) from site_search_page_daily s where s.site_id = :site
                   and s.page = c.url and s.day between c.captured_at::date - 14 and c.captured_at::date - 1), 0) as clicks_before,
               coalesce((select sum(clicks) from site_search_page_daily s where s.site_id = :site
                   and s.page = c.url and s.day between c.captured_at::date + 1 and c.captured_at::date + 14), 0) as clicks_after,
               coalesce((select sum(sessions) from site_traffic_landing_daily l where l.site_id = :site
                   and l.landing_page = {PAGE_PATH.format(col="c.url")}
                   and l.day between c.captured_at::date - 14 and c.captured_at::date - 1), 0) as visits_before,
               coalesce((select sum(sessions) from site_traffic_landing_daily l where l.site_id = :site
                   and l.landing_page = {PAGE_PATH.format(col="c.url")}
                   and l.day between c.captured_at::date + 1 and c.captured_at::date + 14), 0) as visits_after
        from changed c
        """,
        site=ctx.site_id,
        since=ctx.since,
    )
    found = [
        r
        for r in found
        if max(r["clicks_before"], r["clicks_after"]) >= 20
        or max(r["visits_before"], r["visits_after"]) >= 20
    ]
    found.sort(key=lambda r: -(r["clicks_before"] + r["clicks_after"]))
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages that changed 3 to 5 weeks ago (2 weeks before against 2 weeks after):",
            [
                f"- {r['url']} · changed {r['day']}: {r['fields']} · Google clicks"
                f" {r['clicks_before']} → {r['clicks_after']} · visits"
                f" {r['visits_before']} → {r['visits_after']}"
                for r in found[:5]
            ],
        ),
    )


async def social_post_impact(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    found = await rows(
        db,
        """
        with posts as (
            select 'X' as network, text, url, posted_at, likes, impressions
            from social_twitter_posts where site_id = :site and posted_at is not null
            union all
            select 'LinkedIn', text, url, posted_at, likes, null
            from social_linkedin_posts where site_id = :site and posted_at is not null
            union all
            select 'Reddit', title || ': ' || text, url, posted_at, score, null
            from social_reddit_posts where site_id = :site and posted_at is not null
        )
        select p.network, left(p.text, 160) as text, p.url, p.posted_at::date as day, p.likes,
               p.impressions,
               (select sum(sessions) from site_traffic_totals_daily t where t.site_id = :site
                   and t.day between p.posted_at::date and p.posted_at::date + 2) as visits_after,
               (select sum(sessions) from site_traffic_totals_daily t where t.site_id = :site
                   and t.day between p.posted_at::date - 7 and p.posted_at::date - 5) as visits_before
        from posts p
        where p.posted_at < now() - interval '3 days'
          and p.posted_at > coalesce(cast(:since as timestamptz) - interval '3 days', now() - interval '60 days')
        order by p.posted_at desc
        limit 10
        """,
        site=ctx.site_id,
        since=ctx.since,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Posts since the last run:",
            [
                f"- {r['network']} · {r['day']} · {r['likes'] or 0} likes"
                + (f" · {r['impressions']} impressions" if r["impressions"] is not None else "")
                + f" · visits in the 3 days after: {r['visits_after'] if r['visits_after'] is not None else 'no data'}"
                f", same weekdays the week before: {r['visits_before'] if r['visits_before'] is not None else 'no data'}"
                f" · {r['url'] or ''}\n  {r['text']!r}"
                for r in found
            ],
        ),
    )


async def channel_mix(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_traffic_channels_daily", ctx.site_id, ctx.since):
        return NO_WORK
    found = await rows(
        db,
        """
        with last as (select max(day) as d from site_traffic_channels_daily where site_id = :site),
        c as (
            select channel,
                   sum(sessions) filter (where day > last.d - 30) as s_now,
                   sum(sessions) filter (where day <= last.d - 30 and day > last.d - 60) as s_before,
                   sum(key_events) filter (where day > last.d - 30) as ke_now
            from site_traffic_channels_daily, last
            where site_id = :site and day > last.d - 60
            group by channel
        )
        select channel, coalesce(s_now, 0) as s_now, coalesce(s_before, 0) as s_before,
               coalesce(ke_now, 0) as ke_now,
               sum(coalesce(ke_now, 0)) over () / nullif(sum(coalesce(s_now, 0)) over (), 0) as site_rate
        from c
        """,
        site=ctx.site_id,
    )
    moved = [
        r
        for r in found
        if max(r["s_now"], r["s_before"]) >= 100
        and abs(r["s_now"] - r["s_before"]) >= 0.25 * max(r["s_before"], 1)
    ]
    if not moved:
        return NO_WORK
    moved.sort(key=lambda r: -abs(r["s_now"] - r["s_before"]))
    return CheckResult(
        work=True,
        context=lines(
            "Channels that moved (last 30 days against the 30 days before):",
            [
                f"- {r['channel']}: {r['s_now']} visits against {r['s_before']}"
                f" ({pct(r['s_now'], r['s_before'])}) · key events per visit"
                f" {(r['ke_now'] / r['s_now'] * 100) if r['s_now'] else 0:.2f}%"
                f" (site average {(r['site_rate'] or 0) * 100:.2f}%)"
                for r in moved[:8]
            ],
        ),
    )


async def tracking_check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_page_daily", ctx.site_id, ctx.since):
        return NO_WORK
    found = await rows(
        db,
        f"""
        with last as (
            select least(
                (select max(day) from site_search_page_daily where site_id = :site),
                (select max(day) from site_traffic_landing_daily where site_id = :site)
            ) as d
        ),
        gsc as (
            select {PAGE_PATH.format(col="page")} as path, min(page) as page, sum(clicks) as clicks
            from site_search_page_daily, last
            where site_id = :site and day > last.d - 14
            group by 1
        ),
        ga as (
            select landing_page as path, sum(sessions) as visits
            from site_traffic_landing_daily, last
            where site_id = :site and day > last.d - 14 and channel = 'Organic Search'
            group by 1
        )
        select gsc.page, gsc.clicks, coalesce(ga.visits, 0) as visits
        from gsc left join ga using (path)
        where gsc.clicks >= 20 and coalesce(ga.visits, 0) < gsc.clicks * 0.5
        order by gsc.clicks desc
        limit 20
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages with Google clicks but few organic visits in Analytics (last 14 days):",
            [f"- {r['page']} · {r['clicks']} clicks · {r['visits']} visits" for r in found],
        ),
    )


async def patterns(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, HISTORY):
        return CheckResult(work=False, reason=NOT_ENOUGH_HISTORY)
    found = await rows(
        db,
        """
        with t as (
            select 'visits' as metric, day, sessions::float as v
            from site_traffic_totals_daily where site_id = :site
            union all
            select 'Google clicks', day, sum(clicks)::float
            from site_search_page_daily where site_id = :site group by day
        ),
        m as (
            select metric, count(*) as days, min(day) as first_day, max(day) as last_day
            from t group by metric
        ),
        w as (
            select metric, extract(isodow from day)::int as dow, avg(v) as avg_v
            from t group by metric, extract(isodow from day)
        )
        select m.metric, m.days, m.first_day, m.last_day,
               array_agg(round(w.avg_v::numeric) order by w.dow) as weekdays
        from m join w using (metric)
        group by m.metric, m.days, m.first_day, m.last_day
        """,
        site=ctx.site_id,
    )
    enough = [r for r in found if r["days"] >= HISTORY_DAYS]
    if not enough:
        return NO_WORK
    names = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    return CheckResult(
        work=True,
        context=lines(
            "Daily series with enough history:",
            [
                f"- {r['metric']}: {r['days']} days from {r['first_day']} to {r['last_day']}"
                f" · average by weekday: "
                + ", ".join(f"{d} {v}" for d, v in zip(names, r["weekdays"], strict=False))
                for r in enough
            ],
        ),
    )


async def topic_performance(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    found = await rows(
        db,
        """
        with last as (select max(day) as d from site_traffic_landing_daily where site_id = :site),
        lp as (
            select coalesce(nullif(split_part(split_part(landing_page, '?', 1), '/', 2), ''), '(home)')
                       as section,
                   sum(sessions) as visits, sum(key_events) as key_events,
                   count(distinct landing_page) as pages
            from site_traffic_landing_daily, last
            where site_id = :site and day > last.d - 90
            group by 1
        )
        select section, visits, key_events, pages from lp
        where visits >= 500
        order by visits desc
        limit 12
        """,
        site=ctx.site_id,
    )
    if len(found) < 2:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Landing pages by section (last 90 days):",
            [
                f"- /{r['section']}: {r['visits']} visits over {r['pages']} pages ·"
                f" {r['key_events'] or 0:.0f} key events"
                f" ({(r['key_events'] or 0) / r['visits'] * 100:.2f}% per visit)"
                for r in found
            ],
        ),
    )


async def link_opportunities(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    found = await rows(
        db,
        """
        with theirs as (
            select b.backlinking_domain as domain, max(b.domain_rank) as rank,
                   array_agg(distinct b.site_domain) as competitors,
                   (array_agg(b.backlinking_url order by b.page_rank desc nulls last))[1] as example,
                   (array_agg(b.page_title order by b.page_rank desc nulls last))[1] as title,
                   max(b.created_at) as seen
            from site_backlinks b
            where b.site_id = :site and b.site_domain <> :domain and not b.dismissed
              and not b.is_lost and coalesce(b.backlink_spam_score, 0) < 30
            group by b.backlinking_domain
        )
        select t.* from theirs t
        where not exists (
                  select 1 from site_backlinks o
                  where o.site_id = :site and o.site_domain = :domain
                    and o.backlinking_domain = t.domain
              )
          and not exists (
                  select 1 from site_backlink_prospects p
                  where p.site_id = :site and p.domain = t.domain
              )
          and (cast(:since as timestamptz) is null or t.seen > cast(:since as timestamptz))
        order by t.rank desc nulls last
        limit 20
        """,
        site=ctx.site_id,
        domain=ctx.domain,
        since=ctx.since,
    )
    if not found:
        if not await has_input(db, ctx.site_id, COMPETITOR_BACKLINKS):
            return CheckResult(work=False, reason=NO_COMPETITOR_BACKLINKS)
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Domains that link to competitors but not to this site:",
            [
                f"- {r['domain']} · rank {r['rank'] or '?'} · links to {', '.join(r['competitors'])}"
                f" · example: {r['example']}" + (f" ({r['title']})" if r["title"] else "")
                for r in found
            ],
        ),
    )


async def ai_answers_check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    found = await rows(
        db,
        """
        select q.id, q.text, c.verdict, c.finished_at, c.page_url,
               c.created_at is null or c.created_at < now() - interval '7 days' as due
        from geo_query q
        left join lateral (
            select verdict, finished_at, page_url, created_at from geo_check g
            where g.query_id = q.id and g.site_id = :site
            order by g.seq desc limit 1
        ) c on true
        where q.site_id = :site and q.enabled and q.state = 'tracked'
        order by q.seq
        """,
        site=ctx.site_id,
    )
    if not found:
        return CheckResult(work=False, reason=NO_TRACKED_QUESTIONS)
    due = [r for r in found if r["due"]][:15]
    gaps = [
        r
        for r in found
        if r["verdict"] in ("no_page", "partial", "low_rank")
        and r["finished_at"] is not None
        and (ctx.since is None or r["finished_at"] > ctx.since)
    ]
    if not due and not gaps:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Questions due for a check:",
            [f"- {r['text']} (id {r['id']})" for r in due] or ["- none"],
        )
        + "\n\n"
        + lines(
            "Questions whose latest check shows a gap:",
            [
                f"- {r['text']} (id {r['id']}) · verdict {r['verdict']}"
                + (f" · best page {r['page_url']}" if r["page_url"] else "")
                for r in gaps
            ]
            or ["- none"],
        ),
    )


async def refresh_locations(db: AsyncSession, ctx: CheckContext) -> None:
    now = datetime.now(UTC)
    for loc in await rows(
        db,
        "select id, synced_at from local_locations where site_id = :site order by seq",
        site=ctx.site_id,
    ):
        if loc["synced_at"] is None or now - loc["synced_at"] > SYNC_FRESH_FOR:
            await local_seo_service.sync_in_background(ctx.user_id, ctx.site_id, loc["id"])


def review_line(r: dict[str, Any]) -> str:
    return (
        f"- review id {r['id']} · {r['rating'] or '?'} stars · {r['reviewer'] or 'someone'}"
        f" · {r['day']}\n  {r['text'] or '(no text)'!r}"
    )


async def review_replies(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    await refresh_locations(db, ctx)
    found = await rows(
        db,
        """
        select r.id, r.rating, r.reviewer, left(coalesce(r.text, ''), 600) as text,
               r.posted_at::date as day, l.auto_reply
        from local_reviews r
        join local_locations l on l.id = r.location_id
        where r.site_id = :site and r.reply is null
          and (r.reply_draft is null or r.reply_draft = '')
        order by r.posted_at desc nulls last
        limit 10
        """,
        site=ctx.site_id,
    )
    if not found:
        return NO_WORK
    drafts = [r for r in found if not r["auto_reply"]]
    posts = [r for r in found if r["auto_reply"]]
    parts = []
    if drafts:
        parts.append(
            lines("Reviews to draft a reply for (saved as drafts only):", map(review_line, drafts))
        )
    if posts:
        parts.append(
            lines(
                f"Reviews the owner turned on automatic replies for. Post each reply to Google "
                f"with {REPLY_TOOL}, one call per review, instead of saving a draft:",
                map(review_line, posts),
            )
        )
    return CheckResult(
        work=True,
        context="\n\n".join(parts),
        limited_writes={REPLY_TOOL: ("review_id", frozenset(r["id"] for r in posts))}
        if posts
        else {},
    )


async def profile_vs_website(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    await refresh_locations(db, ctx)
    locations = await rows(
        db,
        """
        select id, title, primary_category, additional_categories, phone, website_uri,
               address_text, regular_hours, description, services, synced_at
        from local_locations where site_id = :site order by seq
        """,
        site=ctx.site_id,
    )
    if not locations:
        return CheckResult(work=False, reason=f"needs_{BUSINESS_PROFILE}")
    profile_changed = await grew_since(db, "local_profile_changes", ctx.site_id, ctx.since)
    site_changed = await grew_since(db, "site_page_versions", ctx.site_id, ctx.since)
    if not (profile_changed or site_changed):
        return NO_WORK
    pages = await rows(
        db,
        """
        select url, title from site_pages
        where site_id = :site and status = 200 and redirect_to is null
        order by depth asc nulls last, inlinks desc nulls last
        limit 15
        """,
        site=ctx.site_id,
    )
    changes = await rows(
        db,
        """
        select field, source, changed_at::date as day from local_profile_changes
        where site_id = :site and (cast(:since as timestamptz) is null or created_at > cast(:since as timestamptz))
        order by changed_at desc limit 10
        """,
        site=ctx.site_id,
        since=ctx.since,
    )
    profile = [
        f"- location id {loc['id']} · {loc['title']}\n"
        f"  category: {loc['primary_category'] or '(none)'} · other categories:"
        f" {loc['additional_categories'] or []}\n"
        f"  phone: {loc['phone'] or '(none)'} · website: {loc['website_uri'] or '(none)'}\n"
        f"  address: {loc['address_text'] or '(none)'}\n"
        f"  hours: {loc['regular_hours'] or '(none)'}\n"
        f"  services: {loc['services'] or []}\n"
        f"  description: {loc['description'] or '(none)'}"
        for loc in locations
    ]
    return CheckResult(
        work=True,
        context=lines("The Business Profile:", profile)
        + "\n\n"
        + lines("Main pages of the site:", [f"- {p['url']} · {p['title'] or ''}" for p in pages])
        + "\n\n"
        + lines(
            "Profile changes since the last run:",
            [f"- {c['day']} · {c['field']} ({c['source']})" for c in changes] or ["- none"],
        ),
    )


COMPETITOR_TARGET = 10
COMPETITOR_QUERIES = 10
COMPETITOR_CANDIDATES = 15


def brand_words(name: str, domain: str) -> list[str]:
    stem = domain.lower().removeprefix("www.").split(".")[0]
    words = {stem, name.lower().replace(" ", ""), *name.lower().split()}
    return sorted(w for w in words if len(w) >= 3)


async def find_competitors(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    site = (
        await rows(
            db,
            "select name, domain, summary, markets, language from site where id = :site",
            site=ctx.site_id,
        )
    )[0]
    if not await has_input(db, ctx.site_id, SITE_PROFILE):
        return CheckResult(work=False, reason=NO_SITE_PROFILE)
    saved = await rows(
        db,
        "select domain, domain_rank from site_competitors where site_id = :site order by domain",
        site=ctx.site_id,
    )
    room = COMPETITOR_TARGET - len(saved)
    if room <= 0:
        return CheckResult(work=False, reason="competitors_full")
    brand = brand_words(site["name"], site["domain"])
    queries = await rows(
        db,
        """
        with last as (select max(day) as d from site_search_daily where site_id = :site)
        select s.query, sum(s.impressions) as imp,
               sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) as pos
        from site_search_daily s, last
        where s.site_id = :site and s.day > last.d - 90
          and not (lower(s.query) like any(:brand))
        group by s.query
        having sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) > 1.5
        order by imp desc limit :limit
        """,
        site=ctx.site_id,
        brand=[f"%{w}%" for w in brand],
        limit=COMPETITOR_QUERIES,
    )
    profile = lines(
        "The website:",
        [
            f"- {site['name']} ({site['domain']})",
            f"- Markets: {', '.join(site['markets'] or []) or 'not set'}",
            f"- What it sells: {site['summary'].strip()}",
        ],
    )
    current = lines(
        f"Competitors already saved ({len(saved)}); add at most {room} more:",
        [f"- {c['domain']} · domain rank {c['domain_rank'] or 'unknown'}" for c in saved]
        or ["- (none yet)"],
    )
    try:
        rivals = await competitor_domains(ctx, site)
    except NoCreditsError:
        return CheckResult(work=False, reason=NO_CREDITS)
    known = {own_domain(c["domain"]) for c in saved}
    rivals = [r for r in rivals if r["domain"] not in known][:COMPETITOR_CANDIDATES]
    overlap = lines(
        "Domains that rank on Google for many of the same keywords as this site:",
        [
            f"- {r['domain']} · {r['sharedKeywords'] or 0} shared keywords"
            f" · average position {r['averagePosition'] or '?'}"
            f" · {r['organicKeywords'] or '?'} keywords in total"
            for r in rivals
        ]
        or ["- (none found; use web search only)"],
    )
    searches = lines(
        "Non-brand searches this site shows for where others rank above it (last 90 days):",
        [
            f'- "{q["query"]}" · {q["imp"]} impressions · average position {q["pos"]:.1f}'
            for q in queries
        ]
        or ["- (no Search Console data; use web search only)"],
    )
    return CheckResult(work=True, context="\n\n".join([profile, current, overlap, searches]))


async def competitor_domains(ctx: CheckContext, site: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        market = markets(site["markets"] or [], site.get("language"))[0]
        return await seo_data.competitor_domains(
            Caller(user_id=ctx.user_id, site_id=ctx.site_id),
            site["domain"],
            market,
            COMPETITOR_CANDIDATES * 3,
        )
    except NoCreditsError:
        raise
    except (ProviderError, ValueError) as exc:
        log.warning("find_competitors.overlap_failed", site_id=ctx.site_id, error=str(exc))
        return []


QUESTION_WORDS = (
    "who",
    "what",
    "when",
    "where",
    "why",
    "how",
    "which",
    "is",
    "are",
    "does",
    "should",
)
QUESTION_PATTERN = rf"^({'|'.join(QUESTION_WORDS)})\s+\S"
QUESTION = re.compile(QUESTION_PATTERN, re.IGNORECASE)
QUESTION_DAYS = 90
QUESTION_IMPRESSIONS = 20
QUESTION_LIMIT = 15
QUESTION_CANDIDATES = 300


def is_question(query: str) -> bool:
    return bool(QUESTION.match(query.strip()))


def pick_questions(found: list[dict[str, Any]], brand: list[str]) -> list[dict[str, Any]]:
    kept = [
        r
        for r in found
        if is_question(r["query"])
        and r["imp"] >= QUESTION_IMPRESSIONS
        and not any(w in r["query"].lower() for w in brand)
    ]
    kept.sort(key=lambda r: (-r["imp"], r["query"]))
    return kept[:QUESTION_LIMIT]


def group_by_page(picked: list[dict[str, Any]]) -> list[tuple[str, list[dict[str, Any]]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for r in picked:
        groups.setdefault(r["page"], []).append(r)
    return sorted(groups.items(), key=lambda g: (-sum(r["imp"] for r in g[1]), g[0]))


def question_line(r: dict[str, Any]) -> str:
    rate = r["clk"] / r["imp"] * 100 if r["imp"] else 0
    return (
        f'  "{r["query"]}" · {r["imp"]} impressions · {r["clk"]} clicks'
        f" ({rate:.1f}% click rate) · position {r['pos']:.1f}"
    )


def page_line(page: str, r: dict[str, Any]) -> str:
    if r["page_id"] is None:
        return f"- {page} (not in the crawl)"
    return (
        f"- {page} (page id {r['page_id']}) · title: {r['title'] or '(none)'}"
        f" · H1: {r['h1'] or '(none)'}"
    )


async def question_gaps(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_daily", ctx.site_id, ctx.since):
        return NO_WORK
    site = (await rows(db, "select name, domain from site where id = :site", site=ctx.site_id))[0]
    found = await rows(
        db,
        f"""
        with last as (select max(day) as d from site_search_daily where site_id = :site),
        qp as (
            select s.query, s.page, sum(s.impressions) as imp, sum(s.clicks) as clk,
                   sum(s.position * s.impressions) as pos_imp
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - {QUESTION_DAYS}
              and s.query ~* :pattern
            group by s.query, s.page
        ),
        q as (
            select query, sum(imp) as imp, sum(clk) as clk,
                   sum(pos_imp) / nullif(sum(imp), 0) as pos,
                   (array_agg(page order by imp desc, page))[1] as page
            from qp group by query
        )
        select q.query, q.imp, q.clk, q.pos, q.page,
               sp.id as page_id, sp.title, sp.h1[1] as h1
        from q
        left join site_pages sp on sp.site_id = :site and sp.url = q.page
        where q.imp >= {QUESTION_IMPRESSIONS}
          and not exists (
              select 1 from seo_suggestions s
              where s.site_id = :site
                and position(lower(q.query) in lower(
                    s.title || ' ' || s.suggestion || ' ' || coalesce(s.keyword, ''))) > 0
          )
        order by q.imp desc, q.query
        limit {QUESTION_CANDIDATES}
        """,
        site=ctx.site_id,
        pattern=QUESTION_PATTERN,
    )
    picked = pick_questions(found, brand_words(site["name"], site["domain"]))
    if not picked:
        return CheckResult(work=False, reason="no_question_searches")
    return CheckResult(
        work=True,
        context=lines(
            f"Question searches that show this site on Google (last {QUESTION_DAYS} days),"
            " grouped by the page Google shows for each:",
            [
                "\n".join([page_line(page, group[0]), *map(question_line, group)])
                for page, group in group_by_page(picked)
            ],
        ),
    )


SIMILAR_CHUNK_DISTANCE = 0.05
SIMILAR_TEXT = 0.5
SIMILAR_MIN_CHARS = 200
SIMILAR_NEIGHBOURS = 5
SIMILAR_CHUNK_LIMIT = 20000
SIMILAR_TEMPLATE_PAGES = 3
SIMILAR_SHARE = 0.5
SIMILAR_PAIRS = 8


@dataclass(frozen=True)
class SimilarPair:
    a: str
    b: str
    a_share: float
    b_share: float
    shared: list[str]


def similar_pairs(matches: list[dict[str, Any]], totals: dict[str, int]) -> list[SimilarPair]:
    pages_per_chunk: dict[str, set[str]] = {}
    for m in matches:
        pages_per_chunk.setdefault(m["chunk_id"], set()).add(m["other_page"])
    template = {c for c, pages in pages_per_chunk.items() if len(pages) >= SIMILAR_TEMPLATE_PAGES}
    owner = {m["chunk_id"]: m["page_id"] for m in matches}
    body_totals = dict(totals)
    for chunk_id in template:
        body_totals[owner[chunk_id]] = body_totals.get(owner[chunk_id], 1) - 1
    matched: dict[tuple[str, str], set[str]] = {}
    texts: dict[tuple[str, str], list[str]] = {}
    for m in matches:
        if m["chunk_id"] in template:
            continue
        key = (m["page_id"], m["other_page"])
        if m["chunk_id"] not in matched.setdefault(key, set()):
            matched[key].add(m["chunk_id"])
            texts.setdefault(key, []).append(m["text"])
    pairs: list[SimilarPair] = []
    for a, b in {tuple(sorted(k)) for k in matched}:
        a_hits = len(matched.get((a, b), ()))
        b_hits = len(matched.get((b, a), ()))
        a_total = max(body_totals.get(a, 0), 1)
        b_total = max(body_totals.get(b, 0), 1)
        a_share = min(a_hits / a_total, 1.0)
        b_share = min(b_hits / b_total, 1.0)
        if max(a_share, b_share) < SIMILAR_SHARE:
            continue
        pairs.append(SimilarPair(a, b, a_share, b_share, texts.get((a, b)) or texts[(b, a)]))
    pairs.sort(key=lambda p: (-max(p.a_share, p.b_share), p.a, p.b))
    return pairs


def excerpt(text_: str, chars: int = 160) -> str:
    flat = " ".join(text_.split())
    return flat if len(flat) <= chars else flat[:chars].rsplit(" ", 1)[0] + "…"


async def similar_pages(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    if not await has_input(db, ctx.site_id, PAGE_EMBEDDINGS):
        return CheckResult(work=False, reason=NO_PAGE_EMBEDDINGS)
    if not await structure_changed(db, ctx):
        return NO_WORK
    live = f"""
        select ch.id, ch.page_id, ch.embedding, ch.text from site_chunks ch
        join site_pages sp on sp.id = ch.page_id
        where ch.site_id = :site and ch.embedding is not null
          and length(ch.text) >= {SIMILAR_MIN_CHARS} and {LIVE_PAGE}
    """
    totals = {
        r["page_id"]: r["chunks"]
        for r in await rows(
            db,
            f"select page_id, count(*) as chunks from ({live}) c group by page_id",
            site=ctx.site_id,
        )
    }
    matches = await rows(
        db,
        f"""
        with c as ({live} order by sp.updated_at desc limit {SIMILAR_CHUNK_LIMIT})
        select c.id as chunk_id, c.page_id, n.page_id as other_page, c.text
        from c
        cross join lateral (
            select o.page_id, o.text, o.embedding <=> c.embedding as distance
            from site_chunks o
            where o.site_id = :site and o.page_id <> c.page_id and o.embedding is not null
            order by o.embedding <=> c.embedding
            limit {SIMILAR_NEIGHBOURS}
        ) n
        where n.distance < {SIMILAR_CHUNK_DISTANCE}
          and similarity(c.text, n.text) >= {SIMILAR_TEXT}
          and n.page_id = any(:pages)
        """,
        site=ctx.site_id,
        pages=list(totals),
    )
    pairs = similar_pairs(matches, totals)
    if not pairs:
        return NO_WORK
    ids = sorted({p.a for p in pairs} | {p.b for p in pairs})
    pages = {
        r["id"]: r
        for r in await rows(
            db,
            "select id, url, title, canonical from site_pages where site_id = :site and id = any(:ids)",
            site=ctx.site_id,
            ids=ids,
        )
    }
    suggested = await rows(
        db,
        "select urls from seo_suggestions where site_id = :site and cardinality(urls) >= 2",
        site=ctx.site_id,
    )
    known = [set(r["urls"]) for r in suggested]
    grouped = [
        set(r["members"])
        for r in await rows(
            db,
            "select member_page_ids as members from pillar_page_suggestions"
            " where site_id = :site and state = 'review_approved'",
            site=ctx.site_id,
        )
    ]
    picked: list[str] = []
    for pair in pairs:
        a, b = pages.get(pair.a), pages.get(pair.b)
        if a is None or b is None:
            continue
        if a["canonical"] in (b["url"],) or b["canonical"] in (a["url"],):
            continue
        if any({a["url"], b["url"]} <= urls for urls in known):
            continue
        if any({pair.a, pair.b} <= members for members in grouped):
            continue
        picked.append(
            f"- {a['url']} (title: {a['title'] or '(none)'})\n"
            f"  and {b['url']} (title: {b['title'] or '(none)'})\n"
            f"  {round(pair.a_share * 100)}% of the first page and {round(pair.b_share * 100)}%"
            " of the second say nearly the same thing. Shared text, for example:\n"
            + "\n".join(f'  "{excerpt(t)}"' for t in pair.shared[:2])
        )
        if len(picked) >= SIMILAR_PAIRS:
            break
    if not picked:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines("Pairs of pages whose main text is nearly the same:", picked),
    )


SUGGESTED_WAITING_MAX = 20
IDEA_PAGES = 40
IDEA_QUERIES = 40
IDEA_KNOWN = 150


async def question_ideas(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, SITE_PROFILE):
        return CheckResult(work=False, reason=NO_SITE_PROFILE)
    known = await rows(
        db,
        f"""
        select text, state from geo_query where site_id = :site
        order by (state = 'discarded') desc, updated_at desc limit {IDEA_KNOWN}
        """,
        site=ctx.site_id,
    )
    waiting = sum(1 for k in known if k["state"] == "suggested")
    if waiting >= SUGGESTED_WAITING_MAX:
        return CheckResult(work=False, reason="enough_suggested")
    if ctx.since is not None and not (
        await grew_since(db, "site_page_versions", ctx.site_id, ctx.since)
        or await grew_since(db, "site_search_daily", ctx.site_id, ctx.since)
    ):
        return NO_WORK
    site = (
        await rows(
            db,
            "select name, domain, summary, markets from site where id = :site",
            site=ctx.site_id,
        )
    )[0]
    pages = await rows(
        db,
        f"""
        select sp.url, sp.title from site_pages sp
        where sp.site_id = :site and {LIVE_PAGE}
        order by (select count(*) from site_page_links l
                  where l.site_id = :site and l.dst_page_id = sp.id) desc, sp.url
        limit {IDEA_PAGES}
        """,
        site=ctx.site_id,
    )
    queries = await rows(
        db,
        f"""
        with last as (select max(day) as d from site_search_daily where site_id = :site)
        select s.query, sum(s.impressions) as imp
        from site_search_daily s, last
        where s.site_id = :site and s.day > last.d - 90
          and not (lower(s.query) like any(:brand))
        group by s.query order by imp desc limit {IDEA_QUERIES}
        """,
        site=ctx.site_id,
        brand=[f"%{w}%" for w in brand_words(site["name"], site["domain"])],
    )
    by_state: dict[str, list[str]] = {"tracked": [], "suggested": [], "discarded": []}
    for k in known:
        by_state.setdefault(k["state"], []).append(k["text"])
    room = min(10, SUGGESTED_WAITING_MAX - waiting)
    return CheckResult(
        work=True,
        context="\n\n".join(
            [
                lines(
                    "The website:",
                    [
                        f"- {site['name']} ({site['domain']})",
                        f"- Markets: {', '.join(site['markets'] or []) or 'not set'}",
                        f"- What it sells: {site['summary'].strip()}",
                    ],
                ),
                lines(
                    "Its most linked pages:",
                    [f"- {p['url']} · {p['title'] or '(no title)'}" for p in pages] or ["- (none)"],
                ),
                lines(
                    "Non-brand searches that show this site on Google (last 90 days):",
                    [f'- "{q["query"]}" · {q["imp"]} impressions' for q in queries]
                    or ["- (no Search Console data)"],
                ),
                lines(
                    "Questions already tracked:",
                    [f"- {t}" for t in by_state["tracked"]] or ["- (none)"],
                ),
                lines(
                    "Questions already suggested and waiting for the owner:",
                    [f"- {t}" for t in by_state["suggested"]] or ["- (none)"],
                ),
                lines(
                    "Questions the owner discarded; never suggest these or close rewordings:",
                    [f"- {t}" for t in by_state["discarded"]] or ["- (none)"],
                ),
                f"Suggest at most {room} new questions.",
            ]
        ),
    )


CHECKS: dict[str, Check] = {
    "striking_distance": striking_distance,
    "low_ctr_titles": low_ctr_titles,
    "split_searches": split_searches,
    "question_gaps": question_gaps,
    "similar_pages": similar_pages,
    "fading_pages": fading_pages,
    "competitor_gaps": competitor_gaps,
    "find_competitors": find_competitors,
    "site_audit": site_audit,
    "pages_need_links": pages_need_links,
    "key_page_links": key_page_links,
    "link_hygiene": link_hygiene,
    "pillar_pages": pillar_pages,
    "what_changed": what_changed,
    "funnel_watch": funnel_watch,
    "page_change_impact": page_change_impact,
    "social_post_impact": social_post_impact,
    "channel_mix": channel_mix,
    "tracking_check": tracking_check,
    "patterns": patterns,
    "topic_performance": topic_performance,
    "link_opportunities": link_opportunities,
    "ai_answers_check": ai_answers_check,
    "question_ideas": question_ideas,
    "review_replies": review_replies,
    "profile_vs_website": profile_vs_website,
}
