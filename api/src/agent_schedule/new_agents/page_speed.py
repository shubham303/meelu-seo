from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import (
    LIVE_PAGE,
    NO_WORK,
    PAGE_PATH,
    WITHOUT_PAGES,
    CheckContext,
    CheckResult,
    lines,
    rows,
)
from src.agent_schedule.constants import NO_CREDITS, PAGES
from src.agent_schedule.definitions import SeedDefinition
from src.agent_schedule.waiting.inputs import has_input
from src.core.logging import get_logger
from src.providers.errors import NoCreditsError, ProviderError
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data

log = get_logger()

SPEED_PAGES = 5
CLICK_DAYS = 28
OPPORTUNITIES = 4
LCP_GOOD_MS = 2500
CLS_GOOD = 0.1
TBT_GOOD_MS = 200
KB = 1024

METRICS = (
    ("largest-contentful-paint", "LCP"),
    ("cumulative-layout-shift", "CLS"),
    ("total-blocking-time", "TBT"),
    ("first-contentful-paint", "FCP"),
    ("speed-index", "Speed Index"),
)

PROMPT = """Your job: find the pages on this website that load slowly on a phone, and explain to the owner and their developer what to fix first.

Below are Lighthouse results on mobile for the home page and the pages that bring the most visitors, measured just now. Each page shows its performance score, its lab Core Web Vitals (LCP for how fast the main content shows, CLS for how much the layout jumps, TBT for how long scripts block taps, which stands in for INP in a lab test), the biggest savings Lighthouse found, and what the crawl saw when it last rendered the page: how much JavaScript, how many requests, third-party hosts and the largest file.

Only the pages with at least one slow metric are listed. For each one, name the slowest metric and its value next to the target (LCP under 2.5 s, CLS under 0.1, TBT under 200 ms), say the most likely cause from the savings and the render numbers, and give the fix a developer can act on, such as compressing the hero image, deferring a named script or reserving space for an embed. Do not guess at causes the numbers do not support, and when several pages share one cause, say so once.

Save at most 3 suggestions with save_seo_suggestion, kind other, the slowest page first. Each one has a short title naming the page and the metric, under 90 characters, the page in its urls, the cause and the fix in the suggestion, and the measured values with the savings as the evidence. When a save says the suggestion already exists, move on to the next page."""

SEED = SeedDefinition(
    key="page-speed",
    desk="technical-seo",
    desks=["technical-seo"],
    name="Page speed",
    job="How fast your main pages load on a phone, and what slows them down",
    action="ask-technical-seo",
    check="page_speed",
    every_days=7,
    prompt=PROMPT,
    writes=["save_seo_suggestion"],
)


@dataclass(frozen=True)
class SpeedReport:
    url: str
    score: float | None
    metrics: dict[str, tuple[float | None, str]]
    opportunities: list[str]

    def slow(self) -> bool:
        lcp = self.metrics.get("LCP", (None, ""))[0]
        cls = self.metrics.get("CLS", (None, ""))[0]
        tbt = self.metrics.get("TBT", (None, ""))[0]
        return (
            (lcp is not None and lcp > LCP_GOOD_MS)
            or (cls is not None and cls > CLS_GOOD)
            or (tbt is not None and tbt > TBT_GOOD_MS)
        )


def _audit(report: dict[str, Any], key: str) -> dict[str, Any]:
    audits = report.get("audits")
    found = audits.get(key) if isinstance(audits, dict) else None
    return found if isinstance(found, dict) else {}


def speed_report(url: str, report: dict[str, Any] | None) -> SpeedReport | None:
    if not isinstance(report, dict) or not isinstance(report.get("audits"), dict):
        return None
    categories = report.get("categories")
    performance = categories.get("performance") if isinstance(categories, dict) else None
    score = performance.get("score") if isinstance(performance, dict) else None
    metrics: dict[str, tuple[float | None, str]] = {}
    for key, label in METRICS:
        audit = _audit(report, key)
        value = audit.get("numericValue")
        metrics[label] = (
            float(value) if isinstance(value, int | float) else None,
            str(audit.get("displayValue") or ""),
        )
    savings: list[tuple[float, str]] = []
    for key, audit in report["audits"].items():
        if not isinstance(audit, dict):
            continue
        details = audit.get("details")
        if not isinstance(details, dict) or details.get("type") != "opportunity":
            continue
        ms = details.get("overallSavingsMs")
        if not isinstance(ms, int | float) or ms <= 0:
            continue
        title = str(audit.get("title") or key)
        savings.append((float(ms), f"{title} (saves about {ms / 1000:.1f} s)"))
    savings.sort(key=lambda s: -s[0])
    return SpeedReport(
        url=url,
        score=float(score) if isinstance(score, int | float) else None,
        metrics=metrics,
        opportunities=[s[1] for s in savings[:OPPORTUNITIES]],
    )


def render_line(r: dict[str, Any] | None) -> str:
    if r is None:
        return "  The crawl has not rendered this page in a browser yet."
    parts = [
        f"{(r['js_bytes'] or 0) // KB:,} KB of JavaScript",
        f"{(r['total_bytes'] or 0) // KB:,} KB in total",
        f"{r['request_count'] or 0} requests",
        f"{len(r['third_party_hosts'] or [])} third-party hosts",
    ]
    if r["blocked_assets"]:
        parts.append(f"{r['blocked_assets']} blocked files")
    if r["console_errors"]:
        parts.append(f"{r['console_errors']} console errors")
    if r["largest_resource_url"]:
        parts.append(
            f"largest file {r['largest_resource_url']} ({(r['largest_resource_bytes'] or 0) // KB:,} KB)"
        )
    return "  Last render: " + ", ".join(parts) + "."


def report_line(report: SpeedReport, render: dict[str, Any] | None) -> str:
    score = "unknown" if report.score is None else f"{round(report.score * 100)}/100"
    metrics = ", ".join(
        f"{label} {shown or 'not measured'}" for label, (_, shown) in report.metrics.items()
    )
    savings = "; ".join(report.opportunities) if report.opportunities else "no savings were listed"
    return (
        f"- {report.url} · performance {score}\n  {metrics}\n  Biggest savings: {savings}\n"
        + render_line(render)
    )


async def speed_targets(db: AsyncSession, ctx: CheckContext) -> list[dict[str, Any]]:
    return await rows(
        db,
        f"""
        with clicks as (
            select d.page, sum(d.clicks) as clicks
            from site_search_page_daily d
            where d.site_id = :site and d.day > current_date - {CLICK_DAYS}
            group by d.page
        )
        select sp.id, sp.url, coalesce(c.clicks, 0) as clicks, sp.inlinks
        from site_pages sp
        left join clicks c on c.page = sp.url
        where sp.site_id = :site and {LIVE_PAGE} and not sp.shallow
          and coalesce(sp.content_type, 'text/html') ilike '%html%'
        order by ({PAGE_PATH.format(col="sp.url")} = '/') desc,
                 coalesce(c.clicks, 0) desc, sp.inlinks desc, sp.url
        limit {SPEED_PAGES}
        """,
        site=ctx.site_id,
    )


async def latest_renders(db: AsyncSession, ctx: CheckContext, ids: list[str]) -> dict[str, Any]:
    found = await rows(
        db,
        """
        select distinct on (page_id) page_id, js_bytes, total_bytes, request_count,
               third_party_hosts, blocked_assets, console_errors, largest_resource_url,
               largest_resource_bytes
        from site_page_renders
        where site_id = :site and page_id = any(:ids)
        order by page_id, (device = 'mobile') desc, rendered_at desc
        """,
        site=ctx.site_id,
        ids=ids,
    )
    return {r["page_id"]: r for r in found}


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, PAGES):
        return WITHOUT_PAGES
    targets = await speed_targets(db, ctx)
    if not targets:
        return NO_WORK
    renders = await latest_renders(db, ctx, [t["id"] for t in targets])
    caller = Caller(user_id=ctx.user_id, site_id=ctx.site_id)
    measured: list[str] = []
    for target in targets:
        try:
            found = await seo_data.lighthouse(caller, target["url"], "mobile")
        except NoCreditsError:
            return CheckResult(work=False, reason=NO_CREDITS)
        except ProviderError as exc:
            log.warning("page_speed.lighthouse_failed", url=target["url"], error=str(exc))
            continue
        report = speed_report(target["url"], found.get("report"))
        if report is not None and report.slow():
            measured.append(report_line(report, renders.get(target["id"])))
    if not measured:
        return NO_WORK
    return CheckResult(
        work=True,
        context=lines("Pages with at least one slow metric on mobile:", measured),
    )
