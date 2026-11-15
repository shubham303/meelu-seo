import asyncio
import contextlib
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urljoin

from crawlee import ConcurrencySettings, Request
from crawlee.crawlers import AdaptivePlaywrightCrawler, BeautifulSoupCrawler
from crawlee.crawlers._adaptive_playwright._adaptive_playwright_crawling_context import (
    AdaptiveContextError,
)
from crawlee.http_clients import HttpxHttpClient
from crawlee.storage_clients import MemoryStorageClient
from crawlee.storages import Dataset, RequestQueue

from src.core.logging import get_logger
from src.crawl_jobs.schemas import CrawlPlanResponse
from src.crawler_worker.extract import (
    article_format,
    extract,
    shallow_reason,
    static_body_text,
)
from src.crawler_worker.fetching import (
    REDIRECTS,
    USER_AGENT,
    CrawlHttp,
    Robots,
    crawl_headers,
    weigh_images,
)
from src.crawler_worker.probes import probe_crawler_access, probe_host_variants
from src.crawler_worker.public_address import PublicAddressGuard
from src.crawler_worker.render import CRAWLER_PROFILE, DESKTOP, VIEWPORTS, RenderProbe
from src.crawler_worker.settings import crawler_settings
from src.crawler_worker.sink import CrawlSink
from src.crawler_worker.urls import (
    crawlable,
    normalise,
    on_origin,
    origin_of,
    other_host_form,
    same_host,
)

log = get_logger()

GOOGLEBOT = "Googlebot"
OUR_AGENT = "MeeluSEO"
STANDARD_SITEMAP_PATH = "/sitemap.xml"
SITEMAP_PROBES = (
    STANDARD_SITEMAP_PATH,
    "/sitemap_index.xml",
    "/sitemap-index.xml",
    "/sitemap/sitemap.xml",
    "/sitemaps/sitemap.xml",
    "/wp-sitemap.xml",
    "/sitemap/index.xml",
)
FLUSH_SECONDS = 3.0
ORIGIN_RETRY_SECONDS = (2.0, 5.0)
WORD_TOLERANCE = 0.1


def now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass
class CrawlOutcome:
    origin: str
    notes: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(
        default_factory=lambda: {"new": 0, "changed": 0, "unchanged": 0, "error": 0}
    )
    well_known: dict[str, Any] = field(default_factory=dict)
    unreachable_host: bool = False
    unresponsive: str | None = None
    needs_sitemap: bool = False
    stopped: bool = False
    complete: bool = False
    sitemap_complete: bool = False
    queued: int = 0
    seen: int = 0
    fetched: int = 0
    skipped: int = 0
    blocked: int = 0
    link_discovered: int = 0
    sitemap_urls: list[str] = field(default_factory=list)
    sitemaps_used: list[str] = field(default_factory=list)
    sitemap_at_root: bool = False
    sitemaps_listing: list[str] = field(default_factory=list)
    crawler_access: dict | None = None
    host_variants: dict | None = None


def page_result_size(result: Any) -> tuple[int, int] | None:
    for call in getattr(result, "push_data_calls", []):
        for item in call.get("data") if isinstance(call.get("data"), list) else [call.get("data")]:
            if isinstance(item, dict) and item.get("kind") == "page":
                facts = item["facts"]
                return facts["word_count"], len(facts["out_links"])
    return None


def same_rendering(static: Any, browser: Any) -> bool:
    a = page_result_size(static)
    b = page_result_size(browser)
    if a is None or b is None:
        return True
    words_a, links_a = a
    words_b, links_b = b
    if words_b == 0:
        return True
    return words_a >= words_b * (1 - WORD_TOLERANCE) and links_a >= links_b * (1 - WORD_TOLERANCE)


async def page_html(ctx: Any) -> tuple[str, str | None]:
    static = (await ctx.http_response.read()).decode("utf-8", errors="replace")
    try:
        page = ctx.page
    except (AdaptiveContextError, AttributeError):
        page = None
    if page is not None:
        return await page.content(), static
    return static, None


class CrawlRun:
    def __init__(
        self,
        plan: CrawlPlanResponse,
        sink: CrawlSink,
        crawl_token: str | None,
        pages_per_site: int,
    ) -> None:
        self.plan = plan
        self.sink = sink
        self.settings = crawler_settings()
        self.pages_per_site = pages_per_site
        self.guard = PublicAddressGuard()
        self.crawl_token = crawl_token
        self.http = CrawlHttp(self.guard, crawl_token=crawl_token)
        self.declared_origin = (
            origin_of(plan.target.domain)
            if plan.target.domain.startswith("http")
            else f"https://{plan.target.domain}"
        )
        cutoff = datetime.now(UTC) - timedelta(hours=self.settings.meelu_crawl_skip_recent_hours)
        self.prior = {normalise(k.url): k for k in plan.known}
        self.recent = {
            url
            for url, k in self.prior.items()
            if k.last_crawled_at is not None and k.last_crawled_at >= cutoff
        }
        self.skip_cutoff = cutoff
        self.new_room = max(0, pages_per_site - len(self.prior))
        self.admitted: set[str] = set()
        self.over_limit: set[str] = set()
        self.errors: list[dict] = []
        self.hops: list[dict] = []
        self.blocked_seen: set[str] = set()
        self.image_weights: dict[str, dict | None] = {}
        self.image_budget = self.settings.meelu_crawl_image_probe_budget
        self.images_weighed = 0
        self.sitemap_set: set[str] = set()
        self.robots: Robots | None = None
        self.probes: dict[int, RenderProbe] = {}
        self.renders: list[dict] = []
        self.storage = MemoryStorageClient()
        self.storage_alias = f"crawl-{plan.job.id.replace('_', '-')}"
        self.dataset: Dataset | None = None

    def blocked_for_googlebot(self, url: str) -> bool:
        return self.robots is not None and not self.robots.allowed(url, GOOGLEBOT)

    def may_fetch(self, url: str) -> bool:
        return self.robots is None or (
            self.robots.allowed(url, OUR_AGENT) and self.robots.allowed(url, GOOGLEBOT)
        )

    async def resolve_origin(self) -> tuple[str, bool, str]:
        res = await self.http.fetch_page(self.declared_origin)
        for wait in ORIGIN_RETRY_SECONDS:
            if not res.unanswered:
                break
            await asyncio.sleep(wait)
            res = await self.http.fetch_page(self.declared_origin)
        if res.error:
            return self.declared_origin, False, res.error
        target = res.chain[-1]["to"] if res.chain else res.final_url
        return (origin_of(target) if target else self.declared_origin), True, ""

    async def find_sitemaps(self, origin: str, declared: list[str], from_robots: list[str]) -> dict:
        attempts = [declared, from_robots, [urljoin(origin, p) for p in SITEMAP_PROBES]]
        tried: list[str] = []
        for candidates in attempts:
            if not candidates:
                continue
            tried.extend(candidates)
            found = await self.http.read_sitemaps(candidates)
            if found["urls"]:
                standard = urljoin(origin, STANDARD_SITEMAP_PATH)
                at_root = standard in found["used"] or bool(
                    (await self.http.read_sitemaps([standard]))["urls"]
                )
                return {**found, "tried": list(dict.fromkeys(tried)), "at_root": at_root}
        return {
            "urls": [],
            "used": [],
            "listing": [],
            "tried": list(dict.fromkeys(tried)),
            "at_root": False,
        }

    async def run(self) -> CrawlOutcome:
        try:
            return await self._run()
        finally:
            await self.http.close()

    async def _run(self) -> CrawlOutcome:
        origin, reached, why = await self.resolve_origin()
        out = CrawlOutcome(origin=origin)
        if not reached:
            out.unreachable_host = True
            out.stopped = True
            out.notes.append(
                f"{self.declared_origin} did not answer after {len(ORIGIN_RETRY_SECONDS) + 1} tries "
                f"({why}). If the site is up, run the crawl again. The crawl reads only the host on the "
                f"website record, so if the site serves only on the other form (with or without www), "
                f"put that form on the record on the website card on Overview."
            )
            return out
        if origin != self.declared_origin:
            out.notes.append(
                f"{self.declared_origin} redirects to {origin}, so that is the address the crawl read. The two "
                f"host forms are separate websites unless one redirects to the other, and this one does."
            )

        self.robots, llms = await asyncio.gather(
            self.http.load_robots(origin), self.http.load_llms(origin)
        )
        out.well_known = {
            "robots_txt": self.robots.body,
            "robots_status": self.robots.status,
            "robots_fetched_at": self.robots.fetched_at,
            "llms_txt": llms["body"],
            "llms_status": llms["status"],
            "llms_fetched_at": llms["fetched_at"],
        }
        if not self.robots.found:
            out.notes.append("No robots.txt — not a problem in itself, but worth knowing.")

        sitemap = await self.find_sitemaps(
            origin, self.plan.sitemap_urls or [], self.robots.sitemaps
        )
        if not sitemap["urls"]:
            out.needs_sitemap = True
            out.stopped = True
            tried = f"Tried {', '.join(sitemap['tried'][:6])}. " if sitemap["tried"] else ""
            out.notes.append(
                f"No sitemap could be found for {origin}. {tried}The crawl reads the pages a sitemap "
                f"lists and nothing else, so it needs one — add the sitemap URL on the website card on "
                f"Overview and run the crawl again."
            )
            return out

        variant_listed = sum(1 for u in sitemap["urls"] if other_host_form(u, origin))
        on_site = [on_origin(u, origin) for u in sitemap["urls"]]
        on_site = [u for u in on_site if same_host(u, origin)]
        worklist = list(dict.fromkeys(normalise(u) for u in on_site))
        off_site = len(sitemap["urls"]) - len(on_site)
        if off_site > 0:
            out.notes.append(
                f"{off_site} sitemap URL(s) point outside {origin} and were left alone."
            )
        if variant_listed > 0:
            out.notes.append(
                f"{variant_listed} sitemap URL(s) use the other host form, so the crawl read them on {origin}, "
                f"the address on the website record. Listing one host form in the sitemap and serving the "
                f"site on the other without a redirect splits it in two for search engines."
            )
        if not worklist:
            out.needs_sitemap = True
            out.stopped = True
            out.notes.append(
                f"The sitemap for {origin} lists no URLs on that host, so there was nothing to read. "
                f"Check the sitemap URL on the website card on Overview."
            )
            return out

        out.sitemap_urls = worklist
        out.sitemaps_used = sitemap["used"]
        out.sitemap_at_root = sitemap["at_root"]
        out.sitemaps_listing = sitemap["listing"]
        self.sitemap_set = set(worklist)

        access_probe = asyncio.create_task(probe_crawler_access(self.http, origin))
        variant_probe = asyncio.create_task(probe_host_variants(self.http, origin, worklist))

        to_fetch = []
        for url in worklist:
            if url in self.recent:
                out.skipped += 1
            elif not self.may_fetch(url):
                self.record_blocked(url)
            elif self.admit([url]):
                to_fetch.append(url)
        revisit = self.admit(
            [
                url
                for url in dict.fromkeys(
                    normalise(on_origin(u, origin)) for u in [*self.plan.link_frontier, *self.prior]
                )
                if url not in self.sitemap_set
                and same_host(url, origin)
                and crawlable(url)
                and url not in self.recent
                and self.may_fetch(url)
            ]
        )
        to_fetch.extend(revisit)
        out.skipped += sum(1 for url in self.recent if url not in self.sitemap_set)
        budget = len(to_fetch) + max(0, min(len(worklist) * 2, self.new_room))

        await self.crawl(origin, to_fetch, budget, out)
        if self.over_limit:
            out.notes.append(
                f"This website reached its {self.pages_per_site:,}-page limit. Meelu keeps "
                f"re-checking the pages it already has, but {len(self.over_limit):,} new page(s) "
                "were not added. Upgrade to track more of the site."
            )

        unanswered = len(self.errors)
        if unanswered and unanswered >= out.fetched:
            out.unresponsive = (
                f"{unanswered} page(s) did not answer and only {out.fetched} did, so the crawl is not "
                f"treated as complete and nothing already known was removed. Run it again later."
            )
            out.notes.append(out.unresponsive)
        out.sitemap_complete = (
            not out.stopped
            and not out.unresponsive
            and not any(url in self.sitemap_set for url in self.over_limit)
        )
        out.complete = out.sitemap_complete and out.queued == 0 and out.skipped == 0
        out.seen = len(worklist) + out.link_discovered
        if out.skipped:
            out.notes.append(
                f"{out.skipped} page(s) were read in the last "
                f"{self.settings.meelu_crawl_skip_recent_hours:g} hours, so they were skipped this time."
            )
        if out.queued > 0:
            out.notes.append(
                f"{out.link_discovered} linked page(s) outside the sitemap were read and {out.queued} more "
                f"were found but left — the crawl is capped at {budget} pages so link-following cannot "
                f"crowd out the sitemap."
            )
        out.notes.append(f"{len(worklist)} URL(s) came from {', '.join(sitemap['used'])}.")
        if self.blocked_seen:
            out.notes.append(
                f"{len(self.blocked_seen)} URL(s) are disallowed to Googlebot by robots.txt and were recorded "
                f"without being read. Google will not crawl them either."
            )
        if self.images_weighed > 0 and self.image_budget <= 0:
            out.notes.append(
                f"File sizes were measured for the first {self.images_weighed} image(s) found, which is the "
                f"cap for one crawl. Images past it carry no weight on record, so findings about "
                f"oversized or uncompressed images cover only the part of the site that was measured."
            )
        out.blocked = len(self.blocked_seen)
        out.crawler_access = await self._settled(access_probe)
        out.host_variants = await self._settled(variant_probe)
        return out

    async def _settled(self, task: asyncio.Task) -> dict | None:
        try:
            return await task
        except Exception as e:
            log.warning("crawler.probe_failed", error=str(e))
            return None

    def admit(self, urls: list[str]) -> list[str]:
        admitted = []
        for url in urls:
            if url in self.prior or url in self.admitted:
                admitted.append(url)
            elif self.new_room > 0:
                self.new_room -= 1
                self.admitted.add(url)
                admitted.append(url)
            else:
                self.over_limit.add(url)
        return admitted

    def record_blocked(self, url: str) -> None:
        if not self.blocked_for_googlebot(url) or url in self.blocked_seen:
            return
        self.blocked_seen.add(url)
        self.sink.add(
            {
                "url": url,
                "status": None,
                "in_sitemap": url in self.sitemap_set,
                "blocked_by_robots": True,
                "shallow": False,
                "fetch_error": None,
                "redirect_to": None,
                "redirect_final": None,
                "redirect_hops": None,
            }
        )

    def link_candidates(self, origin: str, links: list[dict]) -> tuple[list[str], list[str]]:
        accepted: list[str] = []
        blocked: list[str] = []
        for link in links:
            if link.get("rel") and "nofollow" in link["rel"].lower().split():
                continue
            url = normalise(on_origin(link["url"], origin))
            if not same_host(url, origin) or not crawlable(url) or url in self.recent:
                continue
            if not self.may_fetch(url):
                blocked.append(url)
                continue
            accepted.append(url)
        return list(dict.fromkeys(accepted)), list(dict.fromkeys(blocked))

    def make_crawler(self, budget: int, queue: RequestQueue):
        s = self.settings
        common: dict[str, Any] = {
            "request_manager": queue,
            "max_requests_per_crawl": budget,
            "max_request_retries": 1,
            "ignore_http_error_status_codes": list(range(400, 600)),
            "concurrency_settings": ConcurrencySettings(
                max_concurrency=max(1, self.plan.concurrency),
                desired_concurrency=max(1, min(self.plan.concurrency, 4)),
            ),
            "request_handler_timeout": timedelta(seconds=s.meelu_crawl_request_timeout_seconds * 2),
            "storage_client": self.storage,
            "configure_logging": False,
            "http_client": HttpxHttpClient(
                follow_redirects=False,
                header_generator=None,
                headers={
                    "user-agent": USER_AGENT,
                    "accept": "text/html",
                    **crawl_headers(self.crawl_token),
                },
                timeout=s.meelu_crawl_request_timeout_seconds,
            ),
        }
        if s.meelu_crawl_browser != "1":
            return BeautifulSoupCrawler(parser="lxml", **common)
        return AdaptivePlaywrightCrawler.with_beautifulsoup_static_parser(
            parser_type="lxml",
            result_comparator=same_rendering,
            playwright_crawler_specific_kwargs={
                "browser_type": "chromium",
                "headless": True,
                "browser_new_context_options": {
                    "user_agent": USER_AGENT,
                    **VIEWPORTS[DESKTOP],
                    "extra_http_headers": crawl_headers(self.crawl_token),
                },
                "browser_launch_options": {"chromium_sandbox": False},
            },
            **common,
        )

    async def crawl(self, origin: str, to_fetch: list[str], budget: int, out: CrawlOutcome) -> None:
        if not to_fetch:
            return
        queue = await RequestQueue.open(alias=self.storage_alias, storage_client=self.storage)
        self.dataset = await Dataset.open(alias=self.storage_alias, storage_client=self.storage)
        crawler = self.make_crawler(budget, queue)
        run = self
        alias = self.storage_alias

        @crawler.pre_navigation_hook
        async def guard_navigation(ctx: Any) -> None:
            await run.guard.require_public(ctx.request.url)
            try:
                page = ctx.page
            except (AdaptiveContextError, AttributeError):
                page = None
            if page is not None:

                async def route_guard(route: Any) -> None:
                    if await run.guard.is_public(route.request.url):
                        await route.continue_()
                    else:
                        await route.abort()

                await page.route("**/*", route_guard)

        if self.settings.meelu_crawl_browser == "1":

            @crawler.pre_navigation_hook(playwright_only=True)
            async def attach_probe(ctx: Any) -> None:
                probe = RenderProbe(ctx.request.url, DESKTOP, run.robots, CRAWLER_PROFILE)
                try:
                    await probe.attach(ctx.page)
                except Exception as e:
                    log.warning("crawler.probe_attach_failed", url=ctx.request.url, error=str(e))
                    return
                run.probes[id(ctx.page)] = probe

        @crawler.router.default_handler
        async def handle(ctx: Any) -> None:
            url = normalise(ctx.request.url)
            status = ctx.http_response.status_code
            headers = ctx.http_response.headers
            location = headers.get("location")
            if status in REDIRECTS and location:
                to = normalise(urljoin(url, location))
                await ctx.push_data(
                    {"kind": "hop", "url": url, "status": status, "to": to}, dataset_alias=alias
                )
                if same_host(to, origin) and run.may_fetch(to) and run.admit([to]):
                    await ctx.add_requests([Request.from_url(to)])
                return
            loaded = normalise(ctx.request.loaded_url) if ctx.request.loaded_url else url
            if loaded != url:
                await ctx.push_data(
                    {"kind": "hop", "url": url, "status": None, "to": loaded}, dataset_alias=alias
                )
                url = loaded
            content_type = headers.get("content-type") or ""
            if status >= 400:
                await ctx.push_data(
                    {"kind": "failed", "url": url, "status": status}, dataset_alias=alias
                )
                return
            if "html" not in content_type:
                await ctx.push_data(
                    {
                        "kind": "not_html",
                        "url": url,
                        "status": status,
                        "content_type": content_type,
                    },
                    dataset_alias=alias,
                )
                return
            html, static_html = await page_html(ctx)
            rendered = static_html is not None
            facts = extract(html, url, status)
            facts["static_body_text"] = (
                static_body_text(static_html) if rendered else facts["body_text"]
            )
            render_facts = await run.finish_probe(ctx) if rendered else None
            accepted, blocked = run.link_candidates(origin, facts["out_links"])
            await ctx.push_data(
                {
                    "kind": "page",
                    "facts": facts,
                    "rendered": rendered,
                    "etag": headers.get("etag"),
                    "last_modified": headers.get("last-modified"),
                    "x_robots_tag": headers.get("x-robots-tag"),
                    "content_type": content_type,
                    "blocked_links": blocked,
                    "render": render_facts,
                },
                dataset_alias=alias,
            )
            admitted = run.admit(accepted)
            if admitted:
                await ctx.add_requests([Request.from_url(u) for u in admitted])

        @crawler.failed_request_handler
        async def failed(ctx: Any, error: Exception) -> None:
            run.errors.append(
                {
                    "url": normalise(ctx.request.url),
                    "error": str(error)[:500] or type(error).__name__,
                }
            )

        flusher = asyncio.create_task(self.flush_loop(crawler, out))
        try:
            await crawler.run([Request.from_url(u) for u in to_fetch], purge_request_queue=False)
        finally:
            flusher.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await flusher
        try:
            await self.drain(crawler, out)
            await self.finish_hops(out)
            self.finish_errors(out)
            await self.sink.flush()
            out.queued = max(0, await queue.get_total_count() - await queue.get_handled_count())
            out.stopped = out.stopped or self.sink.stop_requested
        finally:
            await self.dataset.drop()
            await queue.drop()

    async def finish_probe(self, ctx: Any) -> dict | None:
        probe = self.probes.pop(id(ctx.page), None)
        if probe is None:
            return None
        try:
            return await probe.finish(ctx.page)
        except Exception as e:
            return {
                "device": DESKTOP,
                "user_agent_profile": CRAWLER_PROFILE,
                "render_error": str(e)[:500],
            }
        finally:
            await probe.detach()

    async def flush_loop(self, crawler: Any, out: CrawlOutcome) -> None:
        while True:
            await asyncio.sleep(FLUSH_SECONDS)
            await self.drain(crawler, out)
            if await self.sink.heartbeat(out.fetched, out.queued, out.fetched + out.skipped):
                out.stopped = True
                out.notes.append(
                    f"Stopped on request after {out.fetched} page(s). Everything fetched so far was saved."
                )
                crawler.stop("stopped on request")
                return

    async def drain(self, crawler: Any, out: CrawlOutcome) -> None:
        while True:
            page = await self.dataset.get_data(
                offset=self.sink.read_offset, limit=self.plan.batch_size * 4
            )
            if not page.items:
                break
            self.sink.read_offset += len(page.items)
            rows = []
            for item in page.items:
                row = self.record(item, out)
                if row is not None:
                    rows.append(row)
            await self.weigh(rows)
            for row in rows:
                self.sink.add(row)
            await self.sink.flush()

    async def weigh(self, rows: list[dict]) -> None:
        candidates = [r for r in rows if r.get("images")]
        if not candidates or self.image_budget <= 0:
            return
        used = await weigh_images(
            self.http, candidates, self.image_weights, self.image_budget, self.plan.concurrency
        )
        self.image_budget -= used
        self.images_weighed += used

    def record(self, item: dict, out: CrawlOutcome) -> dict | None:
        kind = item.get("kind")
        url = item.get("url") or item.get("facts", {}).get("url")
        listed = url in self.sitemap_set
        if url and url not in self.sitemap_set and kind != "hop":
            out.link_discovered += 1
        if kind == "hop":
            self.hops.append(item)
            return None
        out.fetched += 1
        crawled_at = now_iso()
        if kind == "failed":
            out.counts["error"] += 1
            status = item["status"]
            reason = (
                "gone" if status in (404, 410) else "server-error" if status >= 500 else "blocked"
            )
            return self.failed_row(url, listed, status, reason, crawled_at)
        if kind == "not_html":
            return {
                **self.failed_row(url, listed, item["status"], "not-html", crawled_at),
                "content_type": item["content_type"],
            }
        facts = item["facts"]
        for blocked in item.get("blocked_links", []):
            self.record_blocked(blocked)
        if item.get("render"):
            self.renders.append(
                {
                    "url": facts["url"],
                    "content_hash": facts["content_hash"],
                    "facts": item["render"],
                }
            )
        prior = self.prior.get(facts["url"])
        changed = (
            prior is None or not prior.content_hash or prior.content_hash != facts["content_hash"]
        )
        out.counts["changed" if changed and prior else "new" if changed else "unchanged"] += 1
        reason = shallow_reason(facts)
        return {
            "url": facts["url"],
            "status": facts["status"],
            "content_hash": facts["content_hash"],
            "etag": item.get("etag"),
            "last_modified": item.get("last_modified"),
            "x_robots_tag": item.get("x_robots_tag"),
            "blocked_by_robots": False,
            "last_crawled_at": crawled_at,
            "in_sitemap": listed,
            "content_type": item.get("content_type"),
            "redirect_to": None,
            "redirect_final": None,
            "redirect_hops": None,
            "fetch_error": None,
            "title": facts["title"],
            "title_pixels": facts["title_pixels"],
            "meta_description": facts["meta_description"],
            "h1": facts["h1"],
            "headings": facts["headings"],
            "body_text": facts["body_text"],
            "static_body_text": facts["static_body_text"],
            "links": facts["out_links"],
            "external_links": facts["external_links"],
            "canonical": facts["canonical"],
            "robots_directives": facts["robots_directives"],
            "viewport_meta": facts["viewport_meta"],
            "nosnippet_count": facts["nosnippet_count"],
            "social_meta_count": facts["social_meta_count"],
            "social_meta": facts["social_meta"],
            "has_google_analytics": facts["has_google_analytics"],
            "author": facts["author"],
            "schema_types": facts["schema_types"],
            "schema_nodes": facts["schema_nodes"],
            "lang": facts["lang"],
            "hreflang": facts["hreflang"],
            "images": facts["images"],
            "published_at": facts["published_at"],
            "modified_at": facts["modified_at"],
            "word_count": facts["word_count"],
            "mixed_content": facts["mixed_content"],
            "format": article_format(facts),
            "shallow": bool(reason),
            "shallow_reason": reason,
        }

    def failed_row(
        self,
        url: str,
        listed: bool,
        status: int,
        reason: str,
        crawled_at: str | None,
        error: str | None = None,
    ) -> dict:
        row = {
            "url": url,
            "links": [],
            "external_links": [],
            "status": status,
            "in_sitemap": listed,
            "blocked_by_robots": False,
            "shallow": True,
            "shallow_reason": reason,
            "fetch_error": error,
            "redirect_to": None,
            "redirect_final": None,
            "redirect_hops": None,
        }
        if crawled_at:
            row["last_crawled_at"] = crawled_at
        return row

    async def finish_hops(self, out: CrawlOutcome) -> None:
        to_of = {h["url"]: h for h in self.hops}
        rows = []
        for hop in self.hops:
            chain = [hop]
            seen = {hop["url"]}
            while chain[-1]["to"] in to_of and chain[-1]["to"] not in seen and len(chain) <= 5:
                seen.add(chain[-1]["to"])
                chain.append(to_of[chain[-1]["to"]])
            final = chain[-1]["to"]
            if chain[-1]["to"] in seen or len(chain) > 5:
                out.counts["error"] += 1
                out.notes.append(f"{hop['url']} redirects in a loop or past 5 hops.")
            rows.append(
                {
                    "url": hop["url"],
                    "links": [],
                    "external_links": [],
                    "status": hop["status"],
                    "in_sitemap": hop["url"] in self.sitemap_set,
                    "blocked_by_robots": False,
                    "last_crawled_at": now_iso(),
                    "redirect_to": hop["to"],
                    "redirect_final": final,
                    "redirect_hops": len(chain),
                    "shallow": True,
                    "shallow_reason": "redirect",
                    "fetch_error": None,
                }
            )
        for row in rows:
            self.sink.add(row)
        await self.sink.flush()

    def finish_errors(self, out: CrawlOutcome) -> None:
        for err in self.errors:
            out.counts["error"] += 1
            self.sink.add(
                self.failed_row(
                    err["url"], err["url"] in self.sitemap_set, 0, "unreachable", None, err["error"]
                )
            )
