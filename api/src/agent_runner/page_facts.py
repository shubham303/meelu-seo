import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

HIDDEN = frozenset({"script", "style", "noscript", "template", "svg", "head"})
BLOCKS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "main",
        "header",
        "footer",
        "nav",
        "aside",
        "li",
        "ul",
        "ol",
        "table",
        "tr",
        "td",
        "th",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "br",
        "blockquote",
        "pre",
        "form",
        "figure",
        "figcaption",
        "dd",
        "dt",
    }
)
HEADINGS = {f"h{n}": n for n in range(1, 7)}
SPACES = re.compile(r"[ \t\r\f\v]+")


@dataclass
class PageFacts:
    title: str = ""
    meta_description: str = ""
    h1: list[str] = field(default_factory=list)
    headings: list[dict[str, Any]] = field(default_factory=list)
    body_text: str = ""
    word_count: int = 0
    canonical: str | None = None
    robots_directives: str | None = None
    lang: str | None = None
    schema_types: list[str] = field(default_factory=list)
    author: str | None = None
    published_at: str | None = None
    modified_at: str | None = None
    social_description: str | None = None
    internal_links: int = 0
    external_links: int = 0
    images: int = 0
    images_without_alt: int = 0


class _Collector(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.host = (urlsplit(base_url).hostname or "").lower().removeprefix("www.")
        self.facts = PageFacts()
        self.hidden_depth = 0
        self.in_title = False
        self.in_ld_json = False
        self.ld_json: list[str] = []
        self.heading: tuple[int, list[str]] | None = None
        self.lines: list[str] = []
        self.current: list[str] = []
        self.internal: set[str] = set()
        self.external: set[str] = set()

    def _flush(self) -> None:
        line = SPACES.sub(" ", "".join(self.current)).strip()
        if line:
            self.lines.append(line)
        self.current = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html" and a.get("lang"):
            self.facts.lang = a["lang"].strip() or None
        if tag == "title":
            self.in_title = True
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.in_ld_json = True
        if tag == "meta":
            self._meta(a)
        if tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.facts.canonical = urljoin(self.base_url, a.get("href", "")) or None
        if tag in HIDDEN and tag != "head":
            self.hidden_depth += 1
        if tag in BLOCKS:
            self._flush()
        if tag in HEADINGS and self.hidden_depth == 0:
            self.heading = (HEADINGS[tag], [])
        if tag == "a" and a.get("href"):
            self._link(a["href"])
        if tag == "img":
            self.facts.images += 1
            if not a.get("alt", "").strip():
                self.facts.images_without_alt += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_ld_json:
            self.in_ld_json = False
        if tag in HIDDEN and tag != "head" and self.hidden_depth > 0:
            self.hidden_depth -= 1
        if tag in HEADINGS and self.heading is not None:
            level, parts = self.heading
            text = SPACES.sub(" ", "".join(parts)).strip()
            if text:
                self.facts.headings.append({"level": level, "text": text})
                if level == 1:
                    self.facts.h1.append(text)
            self.heading = None
        if tag in BLOCKS:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.facts.title += data
            return
        if self.in_ld_json:
            self.ld_json.append(data)
            return
        if self.hidden_depth > 0:
            return
        self.current.append(data)
        if self.heading is not None:
            self.heading[1].append(data)

    def _meta(self, a: dict[str, str]) -> None:
        key = (a.get("name") or a.get("property") or "").lower()
        content = a.get("content", "").strip()
        if not content:
            return
        if key == "description":
            self.facts.meta_description = content
        elif key == "robots":
            self.facts.robots_directives = content
        elif key == "author":
            self.facts.author = content
        elif key == "og:description":
            self.facts.social_description = content
        elif key == "article:published_time":
            self.facts.published_at = content
        elif key == "article:modified_time":
            self.facts.modified_at = content

    def _link(self, href: str) -> None:
        target = urljoin(self.base_url, href.strip())
        parts = urlsplit(target)
        if parts.scheme not in ("http", "https"):
            return
        host = (parts.hostname or "").lower().removeprefix("www.")
        clean = target.split("#", 1)[0]
        (self.internal if host == self.host else self.external).add(clean)

    def finish(self) -> PageFacts:
        self._flush()
        facts = self.facts
        facts.title = SPACES.sub(" ", facts.title).strip()
        facts.body_text = "\n".join(self.lines)
        facts.word_count = len(facts.body_text.split())
        facts.internal_links = len(self.internal)
        facts.external_links = len(self.external)
        facts.schema_types = _schema_types(self.ld_json)
        return facts


def _schema_types(blocks: list[str]) -> list[str]:
    found: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            kind = node.get("@type")
            for k in kind if isinstance(kind, list) else [kind]:
                if isinstance(k, str) and k not in found:
                    found.append(k)
            for value in node.values():
                if isinstance(value, (list, dict)):
                    walk(value)

    for raw in blocks:
        try:
            walk(json.loads(raw))
        except ValueError:
            continue
    return found


def extract(html: str, url: str) -> PageFacts:
    collector = _Collector(url)
    collector.feed(html)
    collector.close()
    return collector.finish()


def first_words(body: str, limit: int) -> tuple[str, bool]:
    if len(body.split()) <= limit:
        return body, False
    seen = 0
    lines: list[str] = []
    for line in body.split("\n"):
        words = line.split()
        if seen + len(words) > limit:
            rest = words[: limit - seen]
            if rest:
                lines.append(" ".join(rest))
            break
        lines.append(line)
        seen += len(words)
    return "\n".join(lines), True
