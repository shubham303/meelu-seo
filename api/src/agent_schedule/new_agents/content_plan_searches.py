from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import (
    LIVE_PAGE,
    NO_WORK,
    CheckContext,
    CheckResult,
    brand_words,
    grew_since,
    lines,
    rows,
)
from src.agent_schedule.constants import SEARCH_CONSOLE
from src.agent_schedule.definitions import SEO_WRITES, SeedDefinition

CHECK = "content_plan_searches"
PLAN_KIND = "content_plan"
OPEN_PLANS_MAX = 6
QUERY_DAYS = 90
QUERY_LIMIT = 150
MIN_IMPRESSIONS = 10
ANSWERED_POSITION = 15
KNOWN_PLANS = 40
PAGE_LIMIT = 60

PLAN_RULES = """Keep only keywords worth a page. A cluster's volume is its monthly clickstream searches and its difficulty is the main keyword's keyword difficulty from 0 to 100. Drop clusters under about 50 searches a month, or under about 20 when the site serves one town or a narrow niche, and drop brand keywords and noise. Then judge whether this site can rank: find the highest difficulty among the clusters that are marked as ranked and whose keywords reach the first page in Search Console (site_search_daily, average position 10 or better). Keep a cluster when its difficulty is at most about 10 above that. When the site has no such cluster yet, keep difficulty under about 30. Drop clusters with no difficulty unless their volume is high and the topic is close to what the site sells.

Group the clusters you keep into content plans. A plan is a set of 2 to 6 related pieces on one theme, for example a main guide with the shorter pages that support it, not a single page. Merge searches that ask the same thing into one piece. Each piece gets a working title, its target keyword with its monthly searches, any secondary keywords, the reader's intent, and one sentence on its angle. Do not write the pieces; the owner decides what to write.

Save at most 3 plans with save_seo_suggestion, kind content_plan. Each plan has a short title naming its theme, under 90 characters; the main keyword of its biggest piece as its keyword; every piece listed in the suggestion; and in the evidence why the plan is worth doing, with the searches, their volumes and their difficulty against what the site already ranks for. Put the monthly searches of each target keyword in its facts. Skip themes that an existing plan below already covers, including plans the owner rejected."""

PROMPT = f"""Your job: turn the searches this website shows up for, but does not answer, into content plans the owner can write.

Below are non-brand searches from the last 90 days that showed this site on Google while no page of it ranks well for them, the site's main pages, and the content plans already suggested.

First cluster the site's Search Console queries with create_keyword_clusters_from_search_console, which drops noise and adds clickstream volume. Then, with SQL over seo_keyword_clusters, keep the clusters whose keywords include the unanswered searches below.

{PLAN_RULES}"""


async def known_plans(db: AsyncSession, site_id: str) -> list[dict[str, Any]]:
    return await rows(
        db,
        f"""
        select title, keyword, state from seo_suggestions
        where site_id = :site and kind = '{PLAN_KIND}'
        order by created_at desc limit {KNOWN_PLANS}
        """,
        site=site_id,
    )


def plan_lines(plans: list[dict[str, Any]]) -> list[str]:
    return [f"- {p['title']} · {p['keyword'] or 'no keyword'} · {p['state']}" for p in plans] or [
        "- (none)"
    ]


def too_many_open(plans: list[dict[str, Any]]) -> bool:
    return sum(1 for p in plans if p["state"] == "open") >= OPEN_PLANS_MAX


async def main_pages(db: AsyncSession, site_id: str) -> list[str]:
    pages = await rows(
        db,
        f"""
        select sp.url, sp.title from site_pages sp
        where sp.site_id = :site and {LIVE_PAGE}
        order by (select count(*) from site_page_links l
                  where l.site_id = :site and l.dst_page_id = sp.id) desc, sp.url
        limit {PAGE_LIMIT}
        """,
        site=site_id,
    )
    return [f"- {p['url']} · {p['title'] or '(no title)'}" for p in pages] or ["- (none)"]


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await grew_since(db, "site_search_daily", ctx.site_id, ctx.since):
        return NO_WORK
    plans = await known_plans(db, ctx.site_id)
    if too_many_open(plans):
        return CheckResult(work=False, reason="enough_suggested")
    site = (await rows(db, "select name, domain from site where id = :site", site=ctx.site_id))[0]
    unanswered = await rows(
        db,
        f"""
        with last as (select max(day) as d from site_search_daily where site_id = :site),
        per_query as (
            select s.query, sum(s.impressions) as imp,
                   sum(s.position * s.impressions) / nullif(sum(s.impressions), 0) as pos
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - {QUERY_DAYS}
              and not (lower(s.query) like any(:brand))
            group by s.query
        ),
        best as (
            select s.query, min(s.position) as best_pos
            from site_search_daily s, last
            where s.site_id = :site and s.day > last.d - {QUERY_DAYS}
            group by s.query
        )
        select p.query, p.imp, round(p.pos::numeric, 1) as pos
        from per_query p join best b using (query)
        where p.imp >= {MIN_IMPRESSIONS} and b.best_pos > {ANSWERED_POSITION}
        order by p.imp desc
        limit {QUERY_LIMIT}
        """,
        site=ctx.site_id,
        brand=[f"%{w}%" for w in brand_words(site["name"], site["domain"])],
    )
    if not unanswered:
        return NO_WORK
    return CheckResult(
        work=True,
        context="\n\n".join(
            [
                lines(
                    "Searches that show this site but no page of it ranks in the top 15:",
                    [
                        f'- "{q["query"]}" · {q["imp"]} impressions · average position {q["pos"]}'
                        for q in unanswered
                    ],
                ),
                lines("The site's main pages:", await main_pages(db, ctx.site_id)),
                lines("Content plans already suggested:", plan_lines(plans)),
            ]
        ),
    )


SEED = SeedDefinition(
    key="content-plan-searches",
    desk="seo",
    desks=["seo"],
    name="Content plans from your searches",
    job="Searches you show up for but do not answer, grouped into plans of related pages to write",
    action="ask-seo",
    check=CHECK,
    every_days=30,
    prompt=PROMPT,
    writes=[*SEO_WRITES, "create_keyword_clusters_from_search_console"],
    needs=[SEARCH_CONSOLE],
)
