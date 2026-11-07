import asyncio
import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, TypeVar
from urllib.parse import urljoin
from xml.etree import ElementTree

import httpx
from protego import Protego

from src.crawler_worker.public_address import PrivateAddressError, PublicAddressGuard
from src.crawler_worker.urls import normalise

USER_AGENT = "MeeluSEO/1.0 (+https://www.meelu.tech)"
REDIRECTS = frozenset({301, 302, 303, 307, 308})
MAX_HOPS = 5
SITEMAP_LOC = re.compile(r"\.xml([?#]|$)", re.IGNORECASE)

T = TypeVar("T")
R = TypeVar("R")


CRAWL_HEADER = "x-meelu-crawl"


def crawl_headers(token: str | None) -> dict[str, str]:
    return {CRAWL_HEADER: token} if token else {}


def now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


async def pool(items: list[T], limit: int, work: Callable[[T], Awaitable[R]]) -> list[R]:
    gate = asyncio.Semaphore(max(1, limit))

    async def run(item: T) -> R:
        async with gate:
            return await work(item)

    return list(await asyncio.gather(*(run(item) for item in items)))


@dataclass
class PageFetch:
    url: str
    chain: list[dict] = field(default_factory=list)
    final_url: str | None = None
    status: int | None = None
    html: str | None = None
    error: str | None = None
    unanswered: bool = False
    loop: bool = False
    too_many_hops: bool = False


@dataclass
class Robots:
    parser: Protego | None
    sitemaps: list[str]
    found: bool
    status: int | None
    body: str | None
    fetched_at: str

    def allowed(self, url: str, agent: str) -> bool:
        return self.parser is None or self.parser.can_fetch(url, agent)


class CrawlHttp:
    def __init__(
        self, guard: PublicAddressGuard, outbound: int = 12, crawl_token: str | None = None
    ) -> None:
        self.guard = guard
        self.crawl_token = crawl_token
        self.gate = asyncio.Semaphore(outbound)
        self.client = httpx.AsyncClient(
            follow_redirects=False,
            timeout=httpx.Timeout(20.0, connect=10.0),
            headers={"user-agent": USER_AGENT},
            limits=httpx.Limits(max_connections=outbound, max_keepalive_connections=outbound),
        )

    async def close(self) -> None:
        await self.client.aclose()

    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict | None = None,
        timeout: float = 20.0,
        with_token: bool = True,
    ) -> httpx.Response:
        await self.guard.require_public(url)
        sent = {**(crawl_headers(self.crawl_token) if with_token else {}), **(headers or {})}
        async with self.gate:
            return await self.client.request(method, url, headers=sent, timeout=timeout)

    async def follow(
        self,
        method: str,
        url: str,
        *,
        headers: dict | None = None,
        timeout: float = 20.0,
        with_token: bool = True,
    ) -> httpx.Response:
        current = url
        for _ in range(MAX_HOPS + 1):
            res = await self.request(
                method, current, headers=headers, timeout=timeout, with_token=with_token
            )
            location = res.headers.get("location")
            if res.status_code in REDIRECTS and location:
                current = urljoin(current, location)
                continue
            return res
        raise httpx.TooManyRedirects(f"{url} redirects more than {MAX_HOPS} times.")

    async def fetch_page(self, url: str) -> PageFetch:
        result = PageFetch(url=url)
        current = url
        for _ in range(MAX_HOPS + 1):
            try:
                res = await self.request("GET", current, headers={"accept": "text/html"})
            except (httpx.HTTPError, PrivateAddressError) as e:
                result.error = str(e) or type(e).__name__
                result.unanswered = isinstance(e, httpx.TransportError)
                return result
            location = res.headers.get("location")
            if res.status_code in REDIRECTS and location:
                nxt = normalise(urljoin(current, location))
                result.chain.append({"url": current, "status": res.status_code, "to": nxt})
                if any(h["url"] == nxt for h in result.chain):
                    result.loop = True
                    return result
                current = nxt
                continue
            content_type = res.headers.get("content-type") or ""
            result.final_url = current
            result.status = res.status_code
            result.html = res.text if "html" in content_type else None
            return result
        result.too_many_hops = True
        return result

    async def load_robots(self, origin: str) -> Robots:
        url = urljoin(origin, "/robots.txt")
        try:
            res = await self.follow("GET", url, timeout=10.0)
        except (httpx.HTTPError, PrivateAddressError):
            return Robots(None, [], False, None, None, now_iso())
        if res.status_code >= 400:
            return Robots(None, [], False, res.status_code, None, now_iso())
        body = res.text
        parser = Protego.parse(body)
        return Robots(
            parser, list(parser.sitemaps), True, res.status_code, body[:200_000], now_iso()
        )

    async def load_llms(self, origin: str) -> dict[str, Any]:
        fetched_at = now_iso()
        try:
            res = await self.follow(
                "GET",
                urljoin(origin, "/llms.txt"),
                headers={"accept": "text/plain, text/markdown, */*"},
                timeout=10.0,
            )
        except (httpx.HTTPError, PrivateAddressError):
            return {"status": None, "body": None, "fetched_at": fetched_at}
        if res.status_code >= 400:
            return {"status": res.status_code, "body": None, "fetched_at": fetched_at}
        return {"status": res.status_code, "body": res.text[:200_000], "fetched_at": fetched_at}

    async def read_sitemaps(self, urls: Iterable[str], depth: int = 0) -> dict[str, list[str]]:
        empty: dict[str, list[str]] = {"urls": [], "used": [], "listing": []}
        if depth > 2:
            return empty
        out: list[str] = []
        used: list[str] = []
        listing: list[str] = []
        for url in list(urls)[:50]:
            try:
                res = await self.follow("GET", url, timeout=15.0)
            except (httpx.HTTPError, PrivateAddressError):
                continue
            if res.status_code >= 400:
                continue
            index, locs = parse_sitemap(res.content)
            if index is not None:
                inner = await self.read_sitemaps(index, depth + 1)
                if inner["urls"]:
                    out.extend(inner["urls"])
                    used.extend([url, *inner["used"]])
                listing.extend(inner["listing"])
                continue
            if locs is None:
                continue
            pages = [loc for loc in locs if not SITEMAP_LOC.search(loc.strip())]
            nested = [loc for loc in locs if SITEMAP_LOC.search(loc.strip())]
            inner = await self.read_sitemaps(nested, depth + 1) if nested else empty
            if pages or inner["urls"]:
                out.extend([*pages, *inner["urls"]])
                used.extend([url, *inner["used"]])
            if inner["urls"]:
                listing.append(url)
            listing.extend(inner["listing"])
        return {
            "urls": list(dict.fromkeys(out)),
            "used": list(dict.fromkeys(used)),
            "listing": list(dict.fromkeys(listing)),
        }


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_sitemap(content: bytes) -> tuple[list[str] | None, list[str] | None]:
    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError:
        return None, None
    kind = _local(root.tag)
    locs = [
        (loc.text or "").strip()
        for entry in root
        for loc in entry
        if _local(loc.tag) == "loc" and (loc.text or "").strip()
    ]
    if kind == "sitemapindex":
        return locs, None
    if kind == "urlset":
        return None, locs
    return None, None


IMAGE_PER_PAGE = 25


def _image_type(res: httpx.Response) -> str | None:
    raw = (res.headers.get("content-type") or "").split(";")[0].strip().lower()
    return raw if raw.startswith("image/") else None


def _size(value: str | None) -> int | None:
    try:
        n = int(value or "")
    except ValueError:
        return None
    return n if n > 0 else None


async def probe_image(http: CrawlHttp, url: str) -> dict | None:
    head = None
    try:
        res = await http.follow("HEAD", url, headers={"accept": "image/*,*/*"}, timeout=10.0)
        if res.is_success:
            head = {"bytes": _size(res.headers.get("content-length")), "type": _image_type(res)}
            if head["bytes"]:
                return head
    except (httpx.HTTPError, PrivateAddressError):
        pass
    try:
        res = await http.follow(
            "GET", url, headers={"accept": "image/*,*/*", "range": "bytes=0-0"}, timeout=10.0
        )
        if not res.is_success:
            return head
        total = (res.headers.get("content-range") or "").split("/")[-1]
        rng = {"bytes": _size(total), "type": _image_type(res)}
        if rng["bytes"]:
            return {"bytes": rng["bytes"], "type": rng["type"] or (head or {}).get("type")}
        return head or rng
    except (httpx.HTTPError, PrivateAddressError):
        return head


async def weigh_images(
    http: CrawlHttp, rows: list[dict], cache: dict[str, dict | None], budget: int, concurrency: int
) -> int:
    if budget <= 0:
        return 0
    pending: list[str] = []
    for row in rows:
        for image in row.get("images", [])[:IMAGE_PER_PAGE]:
            if image["src"] not in cache and image["src"] not in pending:
                pending.append(image["src"])
    batch = pending[:budget]
    weights = await pool(batch, concurrency, lambda u: probe_image(http, u))
    for url, weight in zip(batch, weights, strict=True):
        cache[url] = weight
    for row in rows:
        for image in row.get("images", []):
            weight = cache.get(image["src"])
            if not weight:
                continue
            if weight.get("bytes") is not None:
                image["bytes"] = weight["bytes"]
            if weight.get("type") is not None:
                image["type"] = weight["type"]
    return len(batch)
