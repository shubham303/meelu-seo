import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from claude_agent_sdk import SdkMcpTool, create_sdk_mcp_server, tool

from src.agent_runner.page_facts import extract, first_words
from src.agent_runner.public_address import is_public_web_url

WEB_PAGE_SERVER = "webpage"
READ_WEB_PAGE = "read_web_page"
OUR_AGENT = "MeeluSEO"
USER_AGENT = f"Mozilla/5.0 (compatible; {OUR_AGENT}/1.0; +https://www.meelu.tech)"
BODY_WORDS = 1000
MAX_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = httpx.Timeout(20.0, connect=10.0)
NOT_PUBLIC = (
    "Only public http(s) pages can be read; that address is local, private or not a web URL."
)


@dataclass(frozen=True)
class Fetched:
    status: int
    final_url: str
    text: str


class PrivateAddressError(Exception):
    pass


async def fetch_public(url: str) -> Fetched:
    current = url
    async with httpx.AsyncClient(
        follow_redirects=False, timeout=TIMEOUT, headers={"user-agent": USER_AGENT}
    ) as http:
        for _ in range(MAX_REDIRECTS + 1):
            if not await is_public_web_url(current):
                raise PrivateAddressError(current)
            async with http.stream("GET", current) as res:
                if res.is_redirect and res.headers.get("location"):
                    current = urljoin(current, res.headers["location"])
                    continue
                chunks: list[bytes] = []
                size = 0
                async for chunk in res.aiter_bytes():
                    size += len(chunk)
                    if size > MAX_BYTES:
                        break
                    chunks.append(chunk)
                body = b"".join(chunks)
                encoding = res.charset_encoding or "utf-8"
                return Fetched(
                    status=res.status_code,
                    final_url=str(res.url),
                    text=body.decode(encoding, errors="replace"),
                )
    raise httpx.TooManyRedirects(f"More than {MAX_REDIRECTS} redirects.")


async def robots_allows(url: str) -> tuple[bool, str]:
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    try:
        fetched = await fetch_public(f"{origin}/robots.txt")
    except (httpx.HTTPError, PrivateAddressError):
        return True, origin
    if fetched.status >= 400:
        return True, origin
    parser = RobotFileParser()
    parser.parse(fetched.text.splitlines())
    return parser.can_fetch(OUR_AGENT, url), origin


async def read_web_page(url: str) -> str | dict[str, Any]:
    if not await is_public_web_url(url):
        return NOT_PUBLIC
    allowed, origin = await robots_allows(url)
    if not allowed:
        return f"{origin}/robots.txt disallows crawlers from this page, so it was not read."
    try:
        fetched = await fetch_public(url)
    except PrivateAddressError:
        return NOT_PUBLIC
    except httpx.HTTPError as exc:
        return f"The page could not be loaded: {exc}"
    if fetched.status >= 400:
        return f"The site answered HTTP {fetched.status}, so there is no page content to read."
    facts = extract(fetched.text, fetched.final_url)
    body, truncated = first_words(facts.body_text, BODY_WORDS)
    return {
        "url": url,
        "finalUrl": fetched.final_url,
        "status": fetched.status,
        "title": facts.title,
        "metaDescription": facts.meta_description,
        "h1": facts.h1,
        "headings": facts.headings,
        "wordCount": facts.word_count,
        "bodyText": body,
        "truncated": truncated,
        "canonical": facts.canonical,
        "robotsDirectives": facts.robots_directives,
        "lang": facts.lang,
        "schemaTypes": facts.schema_types,
        "author": facts.author,
        "publishedAt": facts.published_at,
        "modifiedAt": facts.modified_at,
        "internalLinks": facts.internal_links,
        "externalLinks": facts.external_links,
        "images": facts.images,
        "imagesWithoutAlt": facts.images_without_alt,
    }


def text_result(value: str | dict[str, Any]) -> dict[str, Any]:
    body = value if isinstance(value, str) else json.dumps(value)
    return {"content": [{"type": "text", "text": body}]}


def web_page_server() -> Any:
    read_tool: SdkMcpTool[Any] = tool(
        READ_WEB_PAGE,
        "Fetch one public web page and return what a crawl records for it: title, meta "
        f"description, headings, word count, schema, dates, link counts and the first {BODY_WORDS} "
        "words of its text. The HTML is read as served, without running scripts; pages the "
        "site's robots.txt disallows are not read.",
        {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Full http(s) address of the page"}
            },
            "required": ["url"],
        },
    )(_read)
    return create_sdk_mcp_server(WEB_PAGE_SERVER, tools=[read_tool])


async def _read(args: dict[str, Any]) -> dict[str, Any]:
    try:
        return text_result(await read_web_page(str(args.get("url", ""))))
    except Exception as exc:
        return text_result(f"The page could not be read: {exc}")
