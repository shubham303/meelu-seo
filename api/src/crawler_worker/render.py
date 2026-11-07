import asyncio
import contextlib
import hashlib
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from src.crawler_worker.extract import extract
from src.crawler_worker.fetching import Robots
from src.crawler_worker.urls import normalise, same_site

SCRIPTS = Path(__file__).parent / "scripts"
COMMON_SCRIPT = (SCRIPTS / "common.js").read_text()
MOBILE_SCRIPT = (SCRIPTS / "mobile.js").read_text()

DESKTOP = "desktop"
MOBILE = "mobile"
GOOGLEBOT_PROFILE = "googlebot"
CRAWLER_PROFILE = "generic"
USER_AGENTS = {
    DESKTOP: (
        "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Googlebot/2.1; "
        "+http://www.google.com/bot.html) Chrome/120.0.0.0 Safari/537.36 MeeluSEO/1.0"
    ),
    MOBILE: (
        "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; "
        "+http://www.google.com/bot.html)"
    ),
}
VIEWPORTS = {
    DESKTOP: {"viewport": {"width": 1366, "height": 900}, "device_scale_factor": 1},
    MOBILE: {
        "viewport": {"width": 412, "height": 915},
        "device_scale_factor": 2.625,
        "is_mobile": True,
        "has_touch": True,
    },
}
RENDER_LOCALE = "en-US"
PAGE_TIMEOUT_S = 45.0
NETWORK_IDLE_S = 1.5
SETTLE_MAX_S = 12.0
SAMPLE_LIMIT = 10
SCRIPT_TYPES = frozenset({"Script"})
ASSET_TYPES = frozenset(
    {"Script", "Stylesheet", "Font", "Image", "Fetch", "XHR", "Document", "Other", "Media"}
)
DATA_TYPES = frozenset({"XHR", "Fetch"})
ACTIVE_TYPES = frozenset({"Script", "Stylesheet", "XHR", "Fetch", "Document"})
PASSIVE_TYPES = frozenset({"Image", "Media", "Font"})
BEACON_PATH = re.compile(r"collect|beacon|track|log|analytics|pixel", re.IGNORECASE)
CORS_MESSAGE = re.compile(r"blocked by CORS policy|No 'Access-Control-Allow-Origin'", re.IGNORECASE)
PRECONNECT = re.compile(
    r"<link[^>]+rel=[\"'](?:preconnect|dns-prefetch)[\"'][^>]*href=[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)


def context_options(device: str, crawl_headers: dict[str, str]) -> dict[str, Any]:
    return {
        **VIEWPORTS[device],
        "user_agent": USER_AGENTS[device],
        "locale": RENDER_LOCALE,
        "extra_http_headers": {"Accept-Language": f"{RENDER_LOCALE},en;q=0.9", **crawl_headers},
    }


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _scheme(url: str) -> str:
    try:
        return urlsplit(url).scheme
    except ValueError:
        return ""


def _path(url: str) -> str:
    try:
        return urlsplit(url).path
    except ValueError:
        return ""


def _number(value: Any, fallback: float = 0) -> Any:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else fallback


def _list(value: Any, cap: int) -> list:
    return value[:cap] if isinstance(value, list) else []


def _schema_hash(node: dict) -> str:
    return hashlib.sha256(f"{node['type']}:{node['json']}".encode()).hexdigest()[:16]


def common_facts(common: Any) -> dict[str, Any]:
    if not isinstance(common, dict):
        return {}
    hreflang = common.get("hreflang")
    return {
        "visible_word_count": _number(common.get("visibleWordCount")),
        "soft404_signal": common.get("soft404Signal") is True,
        "service_worker": common.get("serviceWorker") is True,
        "internal_link_urls": list(
            dict.fromkeys(normalise(str(u)) for u in _list(common.get("internalLinkUrls"), 500))
        ),
        "external_link_hosts": [str(h) for h in _list(common.get("externalLinkHosts"), 100)],
        "uncrawlable_anchors": _number(common.get("uncrawlableAnchors")),
        "uncrawlable_nav_anchors": _number(common.get("uncrawlableNavAnchors")),
        "uncrawlable_samples": _list(common.get("uncrawlableSamples"), SAMPLE_LIMIT),
        "hashbang_links": _number(common.get("hashbangLinks")),
        "meta_fragment": common.get("metaFragment") is True,
        "dangling_fragment_links": _number(common.get("danglingFragmentLinks")),
        "load_more_control": common.get("loadMoreControl") is True,
        "pagination_links": common.get("paginationLinks") is True,
        "images": _list(common.get("images"), 100),
        "images_without_src": _number(common.get("imagesWithoutSrc")),
        "images_without_src_above_fold": _number(common.get("imagesWithoutSrcAboveFold")),
        "shadow_dom_words": _number(common.get("shadowDomWords")),
        "plugin_content": _number(common.get("pluginContent")),
        "title_count": _number(common.get("titleCount")),
        "description_count": _number(common.get("descriptionCount")),
        "canonical_count": _number(common.get("canonicalCount")),
        "canonical_hrefs": [str(h) for h in _list(common.get("canonicalHrefs"), 10)],
        "robots_meta_contents": [str(h) for h in _list(common.get("robotsMetaContents"), 10)],
        "schema_blocks": _number(common.get("schemaBlocks")),
        "schema_invalid_blocks": _number(common.get("schemaInvalidBlocks")),
        "schema_hashes": [
            _schema_hash(n)
            for n in _list(common.get("schemaNodes"), 60)
            if isinstance(n, dict)
            and isinstance(n.get("type"), str)
            and isinstance(n.get("json"), str)
        ],
        "hreflang": hreflang if isinstance(hreflang, dict) else {},
        "hreflang_invalid": _number(common.get("hreflangInvalid")),
        "social_meta_count": _number(common.get("socialMetaCount")),
        "nosnippet_count": _number(common.get("nosnippetCount")),
        "template_tokens_head": _number(common.get("templateTokensHead")),
        "template_tokens_body": _number(common.get("templateTokensBody")),
        "viewport_meta": common.get("viewportMeta")
        if isinstance(common.get("viewportMeta"), str)
        else None,
        "overlay_coverage": _number(common.get("overlayCoverage")),
        "overlay_sample": common.get("overlaySample")
        if isinstance(common.get("overlaySample"), str)
        else None,
    }


def mobile_facts(mobile: Any) -> dict[str, Any]:
    if not isinstance(mobile, dict):
        return {}
    return {
        "hidden_word_count": _number(mobile.get("hiddenWordCount")),
        "hidden_internal_links": _number(mobile.get("hiddenInternalLinks")),
        "viewport_overflow_px": _number(mobile.get("viewportOverflowPx")),
        "small_tap_targets": _number(mobile.get("smallTapTargets")),
        "small_text_ratio": _number(mobile.get("smallTextRatio")),
        "text_chars": _number(mobile.get("textChars")),
    }


class RenderProbe:
    def __init__(
        self, url: str, device: str, robots: Robots | None, profile: str = GOOGLEBOT_PROFILE
    ) -> None:
        self.url = url
        self.device = device
        self.profile = profile
        self.robots = robots
        self.page_host = _host(url)
        self.page_https = _scheme(url) == "https"
        self.requests: dict[str, dict] = {}
        self.failed: list[dict] = []
        self.blocked: list[dict] = []
        self.console_errors: list[dict] = []
        self.third_party: set[str] = set()
        self.exception_count = 0
        self.cors_errors = 0
        self.js_bytes = 0
        self.total_bytes = 0
        self.last_activity = time.monotonic()
        self.in_flight = 0
        self.main_frame_id: str | None = None
        self.main_document_request_id: str | None = None
        self.document_responses = 0
        self.main_frame_navigations = 0
        self.status: int | None = None
        self.document_bytes = 0
        self.session: Any = None

    async def attach(self, page: Any) -> None:
        self.session = await page.context.new_cdp_session(page)
        for event, handler in (
            ("Page.frameNavigated", self._frame_navigated),
            ("Network.requestWillBeSent", self._request),
            ("Network.responseReceived", self._response),
            ("Network.loadingFinished", self._finished),
            ("Network.loadingFailed", self._failed),
            ("Runtime.exceptionThrown", self._exception),
            ("Runtime.consoleAPICalled", self._console),
            ("Log.entryAdded", self._log),
        ):
            self.session.on(event, handler)
        await asyncio.gather(
            self.session.send("Network.enable"),
            self.session.send("Runtime.enable"),
            self.session.send("Page.enable"),
            self.session.send("Log.enable"),
            self.session.send("Network.setCacheDisabled", {"cacheDisabled": True}),
        )

    def _touch(self) -> None:
        self.last_activity = time.monotonic()

    def _is_main_document(self, params: dict) -> bool:
        return params.get("type") == "Document" and (
            self.main_frame_id is None or params.get("frameId") == self.main_frame_id
        )

    def _note_cors(self, text: Any) -> None:
        if CORS_MESSAGE.search(str(text or "")):
            self.cors_errors += 1

    def _frame_navigated(self, params: dict) -> None:
        self._touch()
        frame = params.get("frame") or {}
        if not frame.get("parentId"):
            self.main_frame_id = frame.get("id")

    def _request(self, params: dict) -> None:
        self._touch()
        req = params.get("request") or {}
        url = req.get("url", "")
        kind = params.get("type") or "Other"
        main_document = self._is_main_document(params)
        if params.get("redirectResponse"):
            if main_document:
                self.main_frame_navigations += 1
            prior = self.requests.get(params["requestId"])
            if prior:
                prior["done"] = True
            self.in_flight = max(0, self.in_flight - 1)
        self.in_flight += 1
        entry = {
            "url": url,
            "type": kind,
            "status": None,
            "bytes": 0,
            "error": None,
            "main_document": main_document,
            "done": False,
            "failed": False,
            "blocked": False,
        }
        self.requests[params["requestId"]] = entry
        if main_document:
            self.main_document_request_id = params["requestId"]
        host = _host(url)
        if host and not same_site(url, self.url) and host != self.page_host:
            self.third_party.add(host)
        if (
            self.robots
            and same_site(url, self.url)
            and url != self.url
            and kind in ASSET_TYPES
            and not self.robots.allowed(url, "Googlebot")
        ):
            entry["blocked"] = True
            if len(self.blocked) < SAMPLE_LIMIT:
                self.blocked.append({"url": url, "type": kind})

    def _response(self, params: dict) -> None:
        self._touch()
        entry = self.requests.get(params.get("requestId", ""))
        if not entry:
            return
        entry["status"] = (params.get("response") or {}).get("status")
        if entry["main_document"] and self._is_main_document(params):
            self.document_responses += 1
            if self.document_responses > 1:
                self.main_frame_navigations += 1
            self.status = entry["status"]
            self.main_document_request_id = params["requestId"]

    def _finished(self, params: dict) -> None:
        self._touch()
        self.in_flight = max(0, self.in_flight - 1)
        entry = self.requests.get(params.get("requestId", ""))
        size = int(params.get("encodedDataLength") or 0)
        self.total_bytes += size
        if not entry:
            return
        entry["bytes"] = size
        entry["done"] = True
        if entry["type"] in SCRIPT_TYPES:
            self.js_bytes += size
        if params.get("requestId") == self.main_document_request_id:
            self.document_bytes = size
        if (
            entry["status"] is not None
            and entry["status"] >= 400
            and len(self.failed) < SAMPLE_LIMIT
        ):
            self.failed.append(
                {"url": entry["url"], "status": entry["status"], "type": entry["type"]}
            )

    def _failed(self, params: dict) -> None:
        self._touch()
        self.in_flight = max(0, self.in_flight - 1)
        entry = self.requests.get(params.get("requestId", ""))
        if entry:
            entry["done"] = True
            if not params.get("canceled"):
                entry["failed"] = True
                entry["error"] = params.get("errorText") or "failed"
                if len(self.failed) < SAMPLE_LIMIT:
                    self.failed.append(
                        {"url": entry["url"], "error": entry["error"], "type": entry["type"]}
                    )
        if params.get("blockedReason") == "cors" or re.search(
            "cors", params.get("errorText") or "", re.IGNORECASE
        ):
            self.cors_errors += 1

    def _exception(self, params: dict) -> None:
        self._touch()
        self.exception_count += 1
        details = params.get("exceptionDetails") or {}
        text = (
            (details.get("exception") or {}).get("description")
            or details.get("text")
            or "Uncaught exception"
        )
        self.console_errors.append({"level": "exception", "text": str(text)[:300]})

    def _console(self, params: dict) -> None:
        self._touch()
        text = " ".join(
            str(a.get("value", a.get("description", ""))) for a in params.get("args") or []
        ).strip()
        self._note_cors(text)
        if params.get("type") == "error":
            self.console_errors.append({"level": "error", "text": text[:300]})

    def _log(self, params: dict) -> None:
        self._touch()
        self._note_cors((params.get("entry") or {}).get("text"))

    async def settle(self) -> str:
        until = time.monotonic() + SETTLE_MAX_S
        while time.monotonic() < until:
            if self.in_flight == 0 and time.monotonic() - self.last_activity >= NETWORK_IDLE_S:
                return "idle"
            await asyncio.sleep(0.2)
        return "timeout"

    async def finish(self, page: Any) -> dict[str, Any]:
        settle_reason = await self.settle()
        html = await page.content()
        common = await self._evaluate(page, COMMON_SCRIPT)
        mobile = await self._evaluate(page, MOBILE_SCRIPT) if self.device == MOBILE else None
        final_url = normalise(page.url or self.url)
        facts = extract(html, final_url, 200)

        preconnected = {
            _host(f"https:{m}" if m.startswith("//") else m) for m in PRECONNECT.findall(html)
        }
        entries = list(self.requests.values())

        def first_party(u: str) -> bool:
            return same_site(u, self.url) or _host(u) in preconnected

        def is_failed(e: dict) -> bool:
            return e["failed"] or (e["status"] is not None and e["status"] >= 400)

        def sample(e: dict) -> dict:
            out = {"url": e["url"]}
            if e["status"] is not None:
                out["status"] = e["status"]
            if e["error"]:
                out["error"] = e["error"]
            return out

        data_failures = [
            e
            for e in entries
            if e["type"] in DATA_TYPES
            and is_failed(e)
            and first_party(e["url"])
            and not BEACON_PATH.search(_path(e["url"]))
        ]
        script_failures = [
            e
            for e in entries
            if e["type"] == "Script" and is_failed(e) and same_site(e["url"], self.url)
        ]
        pending = [e for e in entries if not e["done"]]
        largest = max(
            (e for e in entries if e["type"] in ("Script", "Stylesheet")),
            key=lambda e: e["bytes"],
            default=None,
        )

        def mixed(kinds: frozenset) -> int:
            if not self.page_https:
                return 0
            return sum(1 for e in entries if e["type"] in kinds and _scheme(e["url"]) == "http")

        return {
            "device": self.device,
            "user_agent_profile": self.profile,
            "final_url": final_url,
            "status": self.status,
            "document_bytes": self.document_bytes,
            "html_bytes": len(html.encode()),
            "settle_reason": settle_reason,
            "pending_requests": len(pending),
            "pending_samples": [
                {"url": e["url"], "type": e["type"]} for e in pending[:SAMPLE_LIMIT]
            ],
            "main_frame_navigations": self.main_frame_navigations,
            "exception_count": self.exception_count,
            "title": facts["title"],
            "meta_description": facts["meta_description"],
            "canonical": facts["canonical"],
            "h1": facts["h1"],
            "robots_directives": facts["robots_directives"],
            "word_count": facts["word_count"],
            "internal_links": len({link["url"] for link in facts["out_links"]}),
            "schema_types": facts["schema_types"],
            "content_hash": facts["content_hash"],
            "console_errors": len(self.console_errors),
            "console_samples": self.console_errors[:SAMPLE_LIMIT],
            "failed_requests": sum(1 for e in entries if is_failed(e)),
            "failed_samples": self.failed,
            "blocked_assets": sum(1 for e in entries if e["blocked"]),
            "blocked_samples": self.blocked,
            "js_bytes": self.js_bytes,
            "total_bytes": self.total_bytes,
            "request_count": len(self.requests),
            "third_party_hosts": sorted(self.third_party)[:50],
            "failed_data_requests": len(data_failures),
            "failed_data_samples": [sample(e) for e in data_failures[:SAMPLE_LIMIT]],
            "failed_scripts": len(script_failures),
            "failed_script_samples": [sample(e) for e in script_failures[:SAMPLE_LIMIT]],
            "cors_errors": self.cors_errors,
            "websocket_used": any(e["type"] == "WebSocket" for e in entries),
            "mixed_content_active": mixed(ACTIVE_TYPES),
            "mixed_content_passive": mixed(PASSIVE_TYPES),
            "largest_resource_bytes": largest["bytes"] if largest else 0,
            "largest_resource_url": largest["url"] if largest else None,
            **common_facts(common),
            **mobile_facts(mobile),
        }

    async def _evaluate(self, page: Any, script: str) -> Any:
        try:
            return await page.evaluate(script)
        except Exception:
            return None

    async def detach(self) -> None:
        if self.session is not None:
            with contextlib.suppress(Exception):
                await self.session.detach()
            self.session = None


async def render_page(
    browser: Any, url: str, device: str, robots: Robots | None, headers: dict, guard: Any
) -> dict:
    context = await browser.new_context(**context_options(device, headers))
    try:
        page = await context.new_page()

        async def route_guard(route: Any) -> None:
            if await guard.is_public(route.request.url):
                await route.continue_()
            else:
                await route.abort()

        await page.route("**/*", route_guard)
        probe = RenderProbe(url, device, robots)
        await probe.attach(page)
        try:
            await page.goto(url, timeout=PAGE_TIMEOUT_S * 1000, wait_until="load")
        except Exception as e:
            if "ERR_ABORTED" not in str(e):
                return {"device": device, "render_error": str(e)[:500] or type(e).__name__}
        try:
            return await asyncio.wait_for(probe.finish(page), timeout=PAGE_TIMEOUT_S)
        except Exception as e:
            return {"device": device, "render_error": str(e)[:500] or type(e).__name__}
        finally:
            await probe.detach()
    finally:
        await context.close()


async def render_sample(
    sink: Any, robots: Robots | None, headers: dict, guard: Any, limit: int
) -> int:
    from playwright.async_api import async_playwright

    rendered = 0
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, chromium_sandbox=False)
        try:
            for device in (MOBILE, DESKTOP):
                for candidate in await sink.due_renders(device, limit):
                    facts = await render_page(
                        browser, candidate.url, device, robots, headers, guard
                    )
                    await sink.save_render(candidate.page_id, candidate.content_hash, device, facts)
                    rendered += 1
        finally:
            await browser.close()
    return rendered
