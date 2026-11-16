from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import (
    LIVE_PAGE,
    NO_WORK,
    SUGGESTED_WITHIN,
    CheckContext,
    CheckResult,
    lines,
    rows,
    scalar,
)
from src.agent_schedule.constants import SEARCH_CONSOLE
from src.agent_schedule.definitions import SEO_WRITES, SeedDefinition

KEY = "not-in-google"
CHECK = "not_in_google"
PAGES_SHOWN = 12
CLICK_DAYS = 90
RECENT_CHANGE_DAYS = 30
OUT_STATES = ("crawled-not-indexed", "discovered", "unknown-to-google", "excluded", "blocked")

STATE_TEXT = {
    "crawled-not-indexed": "Google read it but chose not to index it",
    "discovered": "Google knows the URL but has not read it yet",
    "unknown-to-google": "Google has never seen this URL",
    "excluded": "Google left it out of the index",
    "blocked": "Google could not read it because something blocks it",
}

PROMPT = """Your job: find important pages of this website that are not in Google's index, explain why each one is out, and say what the owner could do.

Below are pages the owner wants found on Google whose latest Search Console inspection says they are not indexed, or that Google picked a different page as the main version. Each line has the page's clicks and impressions, whether it is a money page, when it last changed, the inspection result and when Google last read it.

For each page, read it from the crawl in site_pages and look at what links to it. Give the most likely reason in plain words: thin or repeated text, few links pointing to it, Google preferring another page, a block or redirect, or simply that Google has not got to it yet. Then say what the owner could do, such as improving the text, linking to it from strong pages, or requesting indexing in Search Console. When Google chose another page as the main one, name that page and say whether it looks like the right choice. Leave out pages that are fine to stay out of Google, and never claim a page will be indexed after a change.

Save at most 5 suggestions with save_seo_suggestion, kind other, the most valuable pages first. Each one has a short title naming the page, under 90 characters, the page in its urls, the reason and what to do in the suggestion, and the inspection result and traffic as the evidence. Use priority p1 for money pages or pages with clicks, and p2 for the rest. When a save says the suggestion already exists, move on to the next page."""

SEED = SeedDefinition(
    key=KEY,
    desk="technical-seo",
    desks=["technical-seo", "seo"],
    name="Not in Google",
    job="Important pages Google has not indexed, why they are out and what you could do",
    action="ask-technical-seo",
    check=CHECK,
    every_days=7,
    prompt=PROMPT,
    writes=SEO_WRITES,
    needs=[SEARCH_CONSOLE],
)

FOUND = f"""
with clicks as (
    select rtrim(page, '/') as page, sum(clicks) as clicks, sum(impressions) as impressions
    from site_search_page_daily
    where site_id = :site and day > current_date - {CLICK_DAYS}
    group by rtrim(page, '/')
),
changed as (
    select page_id, max(captured_at) as changed_at
    from site_page_versions
    where site_id = :site and page_id is not null
    group by page_id
)
select sp.url, sp.title, sp.inlinks, i.index_state, i.coverage_state, i.google_canonical,
       i.last_crawl_time, i.index_checked_at, x.page_type,
       coalesce(c.clicks, 0) as clicks, coalesce(c.impressions, 0) as impressions,
       ch.changed_at,
       ch.changed_at > now() - interval '{RECENT_CHANGE_DAYS} days' as recently_changed
from site_page_index_status i
join site_pages sp on sp.id = i.page_id
left join site_page_llm_extraction x on x.page_id = sp.id
left join clicks c on c.page = rtrim(sp.url, '/')
left join changed ch on ch.page_id = sp.id
where i.site_id = :site and {LIVE_PAGE}
  and (
      i.index_state in ({", ".join(f"'{s}'" for s in OUT_STATES)})
      or (i.google_canonical is not null and rtrim(i.google_canonical, '/') <> rtrim(sp.url, '/'))
  )
  and not exists (
      select 1 from seo_suggestions s
      where s.site_id = :site and sp.url = any(s.urls)
        and s.created_at > now() - interval '{SUGGESTED_WITHIN}'
  )
order by coalesce(c.clicks, 0) desc,
         (x.page_type = 'money') desc nulls last,
         (ch.changed_at > now() - interval '{RECENT_CHANGE_DAYS} days') desc nulls last,
         coalesce(c.impressions, 0) desc,
         sp.inlinks desc,
         sp.url
limit {PAGES_SHOWN}
"""


def state_text(r: dict[str, Any]) -> str:
    if r["index_state"] == "indexed" or r["index_state"] not in STATE_TEXT:
        return f"Google picked {r['google_canonical']} as the main page instead"
    text = STATE_TEXT[r["index_state"]]
    if r["coverage_state"]:
        text += f" ({r['coverage_state']})"
    if r["google_canonical"] and r["google_canonical"].rstrip("/") != r["url"].rstrip("/"):
        text += f", and Google prefers {r['google_canonical']}"
    return text


def page_line(r: dict[str, Any]) -> str:
    crawled = (
        f"Google last read it {r['last_crawl_time'].date()}"
        if r["last_crawl_time"]
        else "Google has no record of reading it"
    )
    changed = f"changed {r['changed_at'].date()}" if r["changed_at"] else "no recorded change"
    return (
        f"- {r['url']} · {state_text(r)} · {crawled} · checked {r['index_checked_at'].date()}"
        f" · {r['clicks']} clicks and {r['impressions']} impressions in {CLICK_DAYS} days"
        f" · {r['inlinks']} pages link to it · type: {r['page_type'] or 'not classified'}"
        f" · {changed}"
    )


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    fresh = await scalar(
        db,
        "select exists(select 1 from site_page_index_status where site_id = :site"
        " and (cast(:since as timestamptz) is null or index_checked_at > cast(:since as timestamptz)))",
        site=ctx.site_id,
        since=ctx.since,
    )
    if not fresh:
        return NO_WORK
    found = await rows(db, FOUND, site=ctx.site_id)
    if not found:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages that are not in Google's index, most valuable first (latest Search Console inspection):",
            [page_line(r) for r in found],
        ),
    )
