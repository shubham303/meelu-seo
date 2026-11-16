from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import (
    LIVE_PAGE,
    NO_WORK,
    PAGE_PATH,
    WITHOUT_PAGES,
    CheckContext,
    CheckResult,
    excerpt,
    lines,
    rows,
)
from src.agent_schedule.constants import PAGES
from src.agent_schedule.definitions import SEO_WRITES, SeedDefinition
from src.agent_schedule.waiting.inputs import has_input

TRUST_PAGES = 8
TRUST_POOL = 30
CLICK_DAYS = 28
EXCERPT_CHARS = 600
SOURCE_SAMPLE = 5
TRUST_TYPES = "('money', 'informational', 'hub')"
PROOF_SCHEMA = ("Person", "Review", "AggregateRating", "Organization", "Article", "BlogPosting")
TRUST_PATH = "(about|team|contact|author|people|reviews|testimonials|case-stud)"

PROMPT = """Your job: check whether the website's most important pages show the signals that make readers and Google trust them, and say what each page is missing.

Below are up to 8 pages that changed since the last check or have not been checked yet, picked from the pages with the most Google clicks, the pages that sell and the main articles. For each page you get what the crawl found: the author it names, its published and updated dates, the structured data types, the outside sources it links to, how many images it has, whether it links to an about, team, contact or reviews page, and the opening of its text. The site-wide pages that build trust are listed first.

Judge each page by what it is for. An article needs a named author with a short bio, a published or updated date, and links to the sources behind its claims. A product or service page needs proof from real customers, such as reviews, testimonials, case studies or results, and an easy way to reach the business. Every page gains from first-hand evidence: the owner's own photos, data, examples or experience instead of generic text. Read the page from site_pages when the opening is not enough to judge. Leave out pages that already show what they need, and never invent facts, people or reviews for the owner to add.

Save at most 4 suggestions with save_seo_suggestion, kind improve_page, the most important page first. Each one has a short title naming the page and what it lacks, under 90 characters, the page in its urls, the missing signals and what to add in plain words in the suggestion, and what the crawl found as the evidence. When a save says the suggestion already exists, move on to the next page."""

SEED = SeedDefinition(
    key="trust-check",
    desk="seo",
    desks=["seo"],
    name="Trust check",
    job="Whether your main pages show who wrote them, where facts come from and proof from customers",
    action="ask-seo",
    check="trust_check",
    every_days=7,
    prompt=PROMPT,
    writes=SEO_WRITES,
)


def source_hosts(external: list[dict[str, Any]] | None, domain: str) -> list[str]:
    hosts: list[str] = []
    for link in external or []:
        if not isinstance(link, dict) or link.get("region") not in (None, "body", "main"):
            continue
        url = str(link.get("url") or "")
        host = url.split("//", 1)[-1].split("/", 1)[0].lower().removeprefix("www.")
        if host and not host.endswith(domain.removeprefix("www.")) and host not in hosts:
            hosts.append(host)
    return hosts


def page_line(r: dict[str, Any], domain: str) -> str:
    hosts = source_hosts(r["external_links"], domain)
    proof = [t for t in r["schema_types"] or [] if t in PROOF_SCHEMA]
    dates = ", ".join(
        f"{label} {value.date().isoformat()}"
        for label, value in (("published", r["published_at"]), ("updated", r["modified_at"]))
        if value is not None
    )
    facts = [
        f"type: {r['page_type'] or 'not classified'}",
        f"{r['clicks']} Google clicks in {CLICK_DAYS} days",
        f"author: {r['author'] or 'none found'}",
        f"dates: {dates or 'none found'}",
        f"structured data: {', '.join(r['schema_types'] or []) or 'none'}"
        + (f" (proof types: {', '.join(proof)})" if proof else ""),
        f"outside sources linked: {len(hosts)}"
        + (f" ({', '.join(hosts[:SOURCE_SAMPLE])})" if hosts else ""),
        f"images: {r['images']}",
        f"links to trust pages: {', '.join(r['trust_links']) if r['trust_links'] else 'none'}",
        f"{r['word_count'] or 0} words",
    ]
    return (
        f"- {r['url']} (title: {r['title'] or '(none)'})\n  "
        + " · ".join(facts)
        + f'\n  Opening: "{excerpt(r["body"] or "", EXCERPT_CHARS)}"'
    )


async def reviewed_runs(db: AsyncSession, ctx: CheckContext) -> int:
    found = await rows(
        db,
        "select count(*) as n from site_agent_runs"
        " where site_id = :site and agent_key = :key and status = 'done'",
        site=ctx.site_id,
        key=SEED.key,
    )
    return int(found[0]["n"]) if found else 0


async def trust_pages(db: AsyncSession, ctx: CheckContext) -> list[dict[str, Any]]:
    window = await reviewed_runs(db, ctx) * TRUST_PAGES
    changed = (
        "true"
        if ctx.since is None
        else "(coalesce(p.content_changed_at, p.created_at) > :since or p.created_at > :since)"
    )
    params: dict[str, Any] = {"site": ctx.site_id, "start": window, "stop": window + TRUST_PAGES}
    if ctx.since is not None:
        params["since"] = ctx.since
    return await rows(
        db,
        f"""
        with clicks as (
            select d.page, sum(d.clicks) as clicks
            from site_search_page_daily d
            where d.site_id = :site and d.day > current_date - {CLICK_DAYS}
            group by d.page
        ),
        pool as (
            select sp.id, sp.url, sp.title, sp.author, sp.published_at, sp.modified_at,
                   sp.schema_types, sp.external_links, jsonb_array_length(sp.images) as images,
                   sp.word_count, coalesce(sp.body_text, sp.static_body_text) as body,
                   sp.content_changed_at, sp.created_at, x.page_type,
                   coalesce(c.clicks, 0) as clicks,
                   row_number() over (
                       order by coalesce(c.clicks, 0) desc, sp.inlinks desc, sp.url
                   ) - 1 as rank
            from site_pages sp
            left join site_page_llm_extraction x on x.page_id = sp.id
            left join clicks c on c.page = sp.url
            where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
              and coalesce(sp.word_count, 0) > 0
              and (coalesce(c.clicks, 0) > 0 or x.page_type in {TRUST_TYPES}
                   or {PAGE_PATH.format(col="sp.url")} = '/')
        ),
        due as (
            select p.*, {changed} as changed from pool p
            where p.rank < {TRUST_POOL}
              and ({changed} or (p.rank >= :start and p.rank < :stop))
        )
        select d.*,
               array(
                   select distinct {PAGE_PATH.format(col="l.dst_url")}
                   from site_page_links l
                   where l.src_page_id = d.id
                     and {PAGE_PATH.format(col="l.dst_url")} ~* '{TRUST_PATH}'
                   order by 1
                   limit 6
               ) as trust_links
        from due d
        order by d.changed desc, d.rank
        limit {TRUST_PAGES}
        """,
        **params,
    )


async def trust_hub(db: AsyncSession, ctx: CheckContext) -> list[str]:
    found = await rows(
        db,
        f"""
        select sp.url from site_pages sp
        where sp.site_id = :site and {LIVE_PAGE}
          and {PAGE_PATH.format(col="sp.url")} ~* '{TRUST_PATH}'
        order by length(sp.url), sp.url
        limit 10
        """,
        site=ctx.site_id,
    )
    return [r["url"] for r in found]


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    pages = await trust_pages(db, ctx)
    if not pages:
        return NO_WORK
    hub = await trust_hub(db, ctx)
    site_line = (
        "Pages on the site about the business and its people: " + ", ".join(hub)
        if hub
        else "The crawl found no about, team, contact or reviews page on the site."
    )
    return CheckResult(
        work=True,
        context=site_line
        + "\n\n"
        + lines("Pages to check:", [page_line(r, ctx.domain) for r in pages]),
    )
