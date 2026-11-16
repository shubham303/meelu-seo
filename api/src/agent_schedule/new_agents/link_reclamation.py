from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import NO_WORK, CheckContext, CheckResult, lines, rows
from src.agent_schedule.constants import NO_CREDITS
from src.agent_schedule.definitions import SeedDefinition
from src.backlinks.constants import GENUINE_MIN_DOMAIN_RANK
from src.backlinks.models.site_backlink import is_paid, is_spam
from src.core.logging import get_logger
from src.providers.errors import NoCreditsError, ProviderError
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.providers.seo_data.shape import own_domain

log = get_logger()

KEY = "link-reclamation"
CHECK = "link_reclamation"
FIRST_LOOK_DAYS = 60
OVERLAP_DAYS = 1
LOST_FETCH = 50
LOST_SHOWN = 15
DEAD_SHOWN = 15

NORMAL_URL = "rtrim(lower(regexp_replace({col}, '^https?://(www\\.)?', '')), '/')"

PROMPT = """Your job: win back links this website already earned.

Below are two lists. The first is sites that linked to this website and recently stopped. The second is sites that still link here, but to a page that is now gone, an error or a redirect to the wrong place.

For each one worth keeping, pick the live page on this site that best fits what the link was about, from site_pages; never invent a URL. Read the linking page when the anchor and title do not make the topic plain.

- For a lost link, the owner can ask the site to put it back, pointing at that page.
- For a link to a dead page, the owner can add a redirect from the dead page to that page, or ask the site to update the link. Say which you would do first: a redirect is in the owner's hands, so prefer it.

Leave out sites that are spam, link directories or obviously paid placements.

Add at most 8 with add_backlink_prospect: the linking domain, the live page on this site, and a one-line note that says what happened (lost on which date, or links to which dead page) and what to do. Do not look for people to contact and do not write outreach."""


def as_row(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "backlink_spam_score": item.get("backlink_spam_score"),
        "domain_spam_score": None,
        "page_external_links": item.get("page_from_external_links"),
        "is_ip": item.get("domain_from_is_ip"),
        "link_attributes": item.get("attributes") or [],
        "page_title": item.get("page_from_title"),
        "backlinking_url": item.get("url_from"),
        "links_from_domain": item.get("group_count"),
    }


def keep_lost(item: dict[str, Any]) -> bool:
    row = as_row(item)
    rank = item.get("domain_from_rank") or 0
    return (
        bool(item.get("url_from"))
        and rank >= GENUINE_MIN_DOMAIN_RANK
        and not is_spam(row)
        and not is_paid(row)
    )


def lost_line(item: dict[str, Any]) -> str:
    seen = str(item.get("last_seen") or "")[:10] or "?"
    anchor = item.get("anchor") or "(no anchor)"
    return (
        f"- {own_domain(item.get('domain_from') or item.get('url_from'))}"
        f" · rank {item.get('domain_from_rank') or '?'} · last seen {seen}"
        f" · from {item.get('url_from')} to {item.get('url_to')} · anchor: {anchor}"
    )


async def lost_links(ctx: CheckContext, known: set[str]) -> list[dict[str, Any]]:
    start = (
        ctx.since - timedelta(days=OVERLAP_DAYS)
        if ctx.since
        else datetime.now(UTC) - timedelta(days=FIRST_LOOK_DAYS)
    )
    items = await seo_data.lost_backlinks(
        Caller(user_id=ctx.user_id, site_id=ctx.site_id), own_domain(ctx.domain), start, LOST_FETCH
    )
    kept: list[dict[str, Any]] = []
    for item in items:
        domain = own_domain(item.get("domain_from") or item.get("url_from"))
        if domain and domain not in known and keep_lost(item):
            known.add(domain)
            kept.append(item)
    return kept[:LOST_SHOWN]


async def dead_targets(db: AsyncSession, ctx: CheckContext) -> list[dict[str, Any]]:
    b_url = NORMAL_URL.format(col="b.backlink_url")
    return await rows(
        db,
        f"""
        with own as (
            select b.backlinking_domain, b.backlinking_url, b.backlink_url, b.anchor,
                   b.domain_rank, {b_url} as key
            from site_backlinks b
            where b.site_id = :site and b.site_domain = :domain and not b.dismissed
        ),
        targeted as (
            select o.*, sp.status, sp.redirect_to,
                   (select t.status from site_pages t
                     where t.site_id = :site and {NORMAL_URL.format(col="t.url")}
                         = {NORMAL_URL.format(col="sp.redirect_to")}
                     limit 1) as redirect_status,
                   exists (
                       select 1 from site_page_versions v
                       where v.site_id = :site and 'removed' = any(v.changed_fields)
                         and {NORMAL_URL.format(col="v.url")} = o.key
                   ) as removed
            from own o
            left join site_pages sp
              on sp.site_id = :site and {NORMAL_URL.format(col="sp.url")} = o.key
        )
        select backlinking_domain as domain, backlinking_url, backlink_url, anchor, domain_rank,
               status, redirect_to, redirect_status, removed
        from targeted t
        where (t.status >= 400
               or (t.status is null and t.removed)
               or (t.redirect_to is not null
                   and (coalesce(t.redirect_status, 0) <> 200
                        or {NORMAL_URL.format(col="t.redirect_to")}
                           = :home)))
          and not exists (
              select 1 from site_backlink_prospects p
              where p.site_id = :site and p.domain = t.backlinking_domain
          )
        order by t.domain_rank desc nulls last
        limit :limit
        """,
        site=ctx.site_id,
        domain=own_domain(ctx.domain),
        home=own_domain(ctx.domain),
        limit=DEAD_SHOWN,
    )


def dead_line(r: dict[str, Any]) -> str:
    if r["redirect_to"]:
        state = f"redirects to {r['redirect_to']}"
        if r["redirect_status"] and r["redirect_status"] != 200:
            state += f", which returns {r['redirect_status']}"
        elif not r["redirect_status"]:
            state += ", which was not crawled"
        else:
            state += ", the home page"
    elif r["status"]:
        state = f"returns {r['status']}"
    else:
        state = "was removed from the site"
    return (
        f"- {r['domain']} · rank {r['domain_rank'] or '?'} · from {r['backlinking_url']}"
        f" to {r['backlink_url']}, which {state} · anchor: {r['anchor'] or '(no anchor)'}"
    )


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    dead = await dead_targets(db, ctx)
    known = {
        r["domain"]
        for r in await rows(
            db,
            """
            select backlinking_domain as domain from site_backlinks
            where site_id = :site and site_domain = :domain
            union
            select domain from site_backlink_prospects where site_id = :site
            """,
            site=ctx.site_id,
            domain=own_domain(ctx.domain),
        )
    }
    lost: list[dict[str, Any]] = []
    if known:
        try:
            lost = await lost_links(ctx, known)
        except NoCreditsError:
            return CheckResult(work=False, reason=NO_CREDITS)
        except ProviderError as exc:
            log.warning("link_reclamation.lost_links_failed", site_id=ctx.site_id, error=str(exc))
    if not lost and not dead:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines(
            "Sites that stopped linking here:", [lost_line(i) for i in lost] or ["- none"]
        )
        + "\n\n"
        + lines(
            "Sites that link to a page that is gone or redirects badly:",
            [dead_line(r) for r in dead] or ["- none"],
        ),
    )


SEED = SeedDefinition(
    key=KEY,
    desk="backlinks",
    desks=["backlinks"],
    name="Link reclamation",
    job="Links you lost, and links that point to pages you removed, with how to win each back",
    action="ask-backlinks",
    check=CHECK,
    every_days=14,
    prompt=PROMPT,
    writes=["add_backlink_prospect"],
    web=True,
)
