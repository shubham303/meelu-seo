from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import (
    NO_WORK,
    CheckContext,
    CheckResult,
    lines,
    rows,
)
from src.agent_schedule.definitions import SEO_WRITES, SeedDefinition

KEY = "something-broke"
CHECK = "something_broke"
PAGES_SHOWN = 10
CLICK_DAYS = 28
FIRST_RUN_DAYS = 7
BIG_DROP = 0.5
MIN_LINKS = 10
MIN_WORDS = 300

PROMPT = """Your job: catch harmful changes to this website's pages since the last crawl, before they cost traffic.

Below are pages whose latest crawl shows a harmful change compared with the crawl before it, such as a page that stopped loading, a new noindex, a canonical tag that now points elsewhere, a missing title or H1, structured data that disappeared, or a big loss of links or text. Each line says what changed, when, and how many Google clicks the page had in the last 28 days.

For each page, read its current state from the crawl in site_pages, and its earlier state from site_page_versions when you need to compare. Leave out changes that look deliberate, such as a page the owner clearly retired and redirected to a good replacement, or a canonical tag that points to a near copy. For the rest, say what broke, why it matters for this page, and the smallest change that would undo the harm. You change nothing yourself.

Save at most 5 suggestions with save_seo_suggestion, kind other, pages with the most clicks first. Each one has a short title naming the page and what broke, under 90 characters, the page in its urls, what changed and how to undo it in the suggestion, and the before and after values, the date and the clicks as the evidence. Use priority p0 when the page had clicks and is now out of Google's reach, p1 for other pages with clicks, and p2 for the rest. When a save says the suggestion already exists, move on to the next page."""

SEED = SeedDefinition(
    key=KEY,
    desk="technical-seo",
    desks=["technical-seo", "seo"],
    name="Something broke",
    job="Pages that changed in a harmful way since the last crawl, such as a new noindex or a lost title",
    action="ask-technical-seo",
    check=CHECK,
    every_days=1,
    prompt=PROMPT,
    writes=SEO_WRITES,
)

CHANGES = f"""
select v.url, v.captured_at, v.changed_fields, v.status, v.title, v.h1, v.canonical,
       v.robots_directives, v.redirect_final, v.schema_types, v.word_count,
       cardinality(v.internal_link_urls) as links,
       p.captured_at as before_at, p.status as before_status, p.title as before_title,
       p.h1 as before_h1, p.canonical as before_canonical,
       p.robots_directives as before_robots, p.redirect_final as before_redirect,
       p.schema_types as before_schema, p.word_count as before_words,
       cardinality(p.internal_link_urls) as before_links,
       coalesce((
           select sum(s.clicks) from site_search_page_daily s
           where s.site_id = :site and rtrim(s.page, '/') = rtrim(v.url, '/')
             and s.day > current_date - {CLICK_DAYS}
       ), 0) as clicks,
       coalesce(sp.inlinks, 0) as inlinks
from site_page_versions v
join lateral (
    select * from site_page_versions p
    where p.site_id = v.site_id and p.url = v.url and p.captured_at < v.captured_at
    order by p.captured_at desc, p.seq desc
    limit 1
) p on true
left join site_pages sp on sp.id = v.page_id
where v.site_id = :site
  and v.created_at > coalesce(cast(:since as timestamptz), now() - interval '{FIRST_RUN_DAYS} days')
  and not (v.changed_fields && array['new', 'returned'])
order by v.url, v.captured_at desc
"""


@dataclass
class Broken:
    url: str
    at: datetime
    clicks: int
    inlinks: int
    harms: list[str] = field(default_factory=list)


def same_url(a: str | None, b: str | None) -> bool:
    return (a or "").rstrip("/").lower() == (b or "").rstrip("/").lower()


def noindex(robots: str | None) -> bool:
    return "noindex" in (robots or "").lower()


def reachable(status: int | None) -> bool:
    return status is not None and status < 400


def harms_of(r: dict[str, Any]) -> list[str]:
    found: list[str] = []
    if "removed" in r["changed_fields"]:
        found.append("the page is gone from the site: the crawl no longer finds it")
    elif reachable(r["before_status"]) and not reachable(r["status"]):
        found.append(f"the page now returns status {r['status']} (it was {r['before_status']})")
    if not noindex(r["before_robots"]) and noindex(r["robots_directives"]):
        found.append(f"a noindex was added (robots: {r['robots_directives']})")
    if (
        r["redirect_final"]
        and not same_url(r["redirect_final"], r["url"])
        and not r["before_redirect"]
    ):
        found.append(f"the page now redirects to {r['redirect_final']}")
    pointed_home = not r["before_canonical"] or same_url(r["before_canonical"], r["url"])
    if pointed_home and r["canonical"] and not same_url(r["canonical"], r["url"]):
        found.append(f"the canonical tag now points to {r['canonical']}")
    if (r["before_title"] or "").strip() and not (r["title"] or "").strip():
        found.append(f'the title was removed (it was "{r["before_title"]}")')
    if [h for h in r["before_h1"] if h.strip()] and not [h for h in r["h1"] if h.strip()]:
        found.append(f'the H1 was removed (it was "{r["before_h1"][0]}")')
    lost_schema = sorted(set(r["before_schema"]) - set(r["schema_types"]))
    if lost_schema:
        found.append(f"structured data disappeared: {', '.join(lost_schema)}")
    before_links, links = r["before_links"] or 0, r["links"] or 0
    if before_links >= MIN_LINKS and links < before_links * BIG_DROP:
        found.append(f"internal links on the page fell from {before_links} to {links}")
    before_words, words = r["before_words"] or 0, r["word_count"] or 0
    if before_words >= MIN_WORDS and words < before_words * BIG_DROP:
        found.append(f"the text shrank from {before_words} to {words} words")
    return found


def collect(found: list[dict[str, Any]]) -> list[Broken]:
    by_url: dict[str, Broken] = {}
    for r in found:
        harms = harms_of(r)
        if not harms:
            continue
        broken = by_url.setdefault(
            r["url"], Broken(r["url"], r["captured_at"], int(r["clicks"]), int(r["inlinks"]))
        )
        broken.at = max(broken.at, r["captured_at"])
        broken.harms.extend(h for h in harms if h not in broken.harms)
    return sorted(by_url.values(), key=lambda b: (-b.clicks, -b.inlinks, b.url))


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    broken = collect(await rows(db, CHANGES, site=ctx.site_id, since=ctx.since))
    if not broken:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Pages with a harmful change since the last run, most clicks first:",
            [
                f"- {b.url} · changed {b.at.date()} · {b.clicks} Google clicks in the last"
                f" {CLICK_DAYS} days · {b.inlinks} pages link to it · " + "; ".join(b.harms)
                for b in broken[:PAGES_SHOWN]
            ],
        ),
    )
