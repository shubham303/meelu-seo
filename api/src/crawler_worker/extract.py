import hashlib
import json
import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Tag

from src.crawler_worker.urls import absolute, same_site

BLOCK_TAGS = (
    "p",
    "li",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "td",
    "th",
    "dd",
    "dt",
    "blockquote",
    "figcaption",
)
HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
DATED_TYPES = frozenset(
    {"article", "blogposting", "newsarticle", "webpage", "product", "recipe", "event"}
)
SCHEMA_VALUE_CHARS = 300
SPACES = re.compile(r"\s+")
NARROW = re.compile(r"[ilj|!.,:;'`]")
WIDE = re.compile(r"[A-Z@#%&WM]")
SENTENCE_END = re.compile(r"[.!?](?=\s)")
MIXED_SOURCES = (
    ("img", "src"),
    ("script", "src"),
    ("iframe", "src"),
    ("source", "src"),
    ("video", "src"),
    ("audio", "src"),
    ("embed", "src"),
    ("object", "data"),
)
GA_SCRIPT = (
    re.compile(r"googletagmanager\.com/gtag/js\?(.*&)?id=(G|GT)-", re.IGNORECASE),
    re.compile(r"googletagmanager\.com/gtm\.js", re.IGNORECASE),
)
GA_INLINE = (
    re.compile(r"gtag\s*\(\s*['\"]config['\"]\s*,\s*['\"](G|GT)-", re.IGNORECASE),
    re.compile(r"googletagmanager\.com/gtm\.js", re.IGNORECASE),
)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:32]


def collapse(text: str) -> str:
    return SPACES.sub(" ", text).strip()


def attr(el: Tag, name: str) -> str:
    value = el.get(name)
    if value is None:
        return ""
    return " ".join(value) if isinstance(value, list) else str(value)


def has_attr(el: Tag, name: str) -> bool:
    return el.get(name) is not None


def schema_lines(value: Any, depth: int = 0) -> list[str]:
    if depth > 4 or value is None:
        return []
    if isinstance(value, bool):
        return [str(value).lower()]
    if isinstance(value, (str, int, float)):
        return [str(value)]
    if isinstance(value, list):
        return [line for v in value for line in schema_lines(v, depth + 1)]
    if isinstance(value, dict):
        out = []
        for k, v in value.items():
            if k.startswith("@"):
                continue
            inner = schema_lines(v, depth + 1)
            if not inner:
                continue
            joined = " ".join(inner).strip()
            if joined:
                out.append(f"{k}: {joined}")
        return out
    return []


def flatten_ld(value: Any, depth: int = 0) -> list[dict]:
    if depth > 3 or not value or not isinstance(value, (dict, list)):
        return []
    if isinstance(value, list):
        return [node for v in value for node in flatten_ld(v, depth + 1)]
    graph = value.get("@graph")
    return [value, *flatten_ld(graph, depth + 1)] if graph else [value]


def stated(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip() != ""
    if isinstance(value, list):
        return any(stated(v) for v in value)
    if isinstance(value, dict):
        return len(value) > 0
    return True


def ld_props(node: dict) -> dict[str, Any]:
    declared = [(k, v) for k, v in node.items() if not k.startswith("@")]
    return {"keys": len(declared), "props": [k for k, v in declared if stated(v)]}


def ld_values(node: dict) -> dict[str, str]:
    values: dict[str, str] = {}
    for key, value in node.items():
        if key.startswith("@"):
            continue
        joined = " ".join(schema_lines(value)).strip()
        if joined:
            values[key] = joined[:SCHEMA_VALUE_CHARS]
    return values


def ld_date(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip().replace("Z", "+00:00")
    try:
        at = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if at.tzinfo is None:
        at = at.replace(tzinfo=UTC)
    if at.year < 1990 or at.year > datetime.now(UTC).year + 1:
        return None
    return at.astimezone(UTC).isoformat().replace("+00:00", "Z")


def title_pixels(title: str | None) -> int | None:
    if not title:
        return None
    px = 0
    for ch in title:
        if NARROW.match(ch):
            px += 4
        elif WIDE.match(ch):
            px += 12
        else:
            px += 8
    return px


def ld_nodes(soup: BeautifulSoup) -> list[dict]:
    nodes: list[dict] = []
    for el in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            nodes.extend(n for n in flatten_ld(json.loads(el.get_text())) if isinstance(n, dict))
        except (ValueError, TypeError):
            continue
    return nodes


def node_types(node: dict) -> list[str]:
    t = node.get("@type")
    if isinstance(t, str):
        return [t]
    if isinstance(t, list):
        return [str(x) for x in t]
    return []


def breadcrumb_targets(nodes: list[dict], url: str) -> set[str]:
    targets: set[str] = set()
    for node in nodes:
        if str(node.get("@type", "")).lower() != "breadcrumblist":
            continue
        items = node.get("itemListElement") or []
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            inner = item.get("item")
            target = None
            if isinstance(inner, dict):
                target = inner.get("@id") or inner.get("url")
            elif isinstance(inner, str):
                target = inner
            target = target or item.get("url")
            resolved = absolute(target, url) if isinstance(target, str) else None
            if resolved:
                targets.add(resolved)
    return targets


def region_of(tag: str, cls: str, id_: str, role: str, aria: str, itemtype: str) -> str | None:
    if (
        "breadcrumb" in cls
        or "breadcrumb" in id_
        or "breadcrumb" in aria
        or "BreadcrumbList" in itemtype
    ):
        return "breadcrumb"
    if (
        re.search(r"pagination|pager|page-numbers", cls)
        or re.search(r"pagination|pager", id_)
        or "pagination" in aria
    ):
        return "pagination"
    if (
        tag == "footer"
        or role == "contentinfo"
        or re.search(r"(^|[\s_-])footer", cls)
        or "footer" in id_
    ):
        return "footer"
    if (
        tag == "header"
        or role == "banner"
        or re.search(r"(^|[\s_-])(site-|page-|main-)?header", cls)
        or re.search(r"^(site-|page-|main-)?header", id_)
    ):
        return "header"
    if (
        tag == "nav"
        or role in ("navigation", "menubar")
        or re.search(r"(^|[\s_-])(nav|menu)", cls)
        or re.search(r"(^|[\s_-])(nav|menu)", id_)
    ):
        return "nav"
    if (
        tag == "aside"
        or role == "complementary"
        or re.search(r"(^|[\s_-])sidebar", cls)
        or "sidebar" in id_
    ):
        return "aside"
    return None


def marked_region(el: Tag) -> str | None:
    node: Any = el
    while isinstance(node, Tag):
        tag = (node.name or "").lower()
        if tag in ("body", "html", "[document]"):
            break
        found = region_of(
            tag,
            attr(node, "class").lower(),
            attr(node, "id").lower(),
            attr(node, "role").lower(),
            attr(node, "aria-label").lower(),
            attr(node, "itemtype"),
        )
        if found:
            return found
        node = node.parent
    return None


def in_breadcrumb_trail(el: Tag, url: str, crumbs: set[str]) -> bool:
    if not crumbs:
        return False
    node = el.parent
    while isinstance(node, Tag) and node.name != "[document]":
        links = node.find_all("a", href=True)
        if len(links) < 2:
            node = node.parent
            continue
        if len(links) > len(crumbs) + 1:
            return False
        return all((absolute(attr(a, "href"), url) or "") in crumbs for a in links)
    return False


def inside(el: Tag, ancestor: Tag | None) -> bool:
    node: Any = el
    while node is not None:
        if node is ancestor:
            return True
        node = node.parent
    return False


def closest_block(el: Tag) -> Tag | None:
    node: Any = el
    while isinstance(node, Tag):
        if node.name in BLOCK_TAGS:
            return node
        node = node.parent
    return None


def sentence_context(text: str, anchor: str, limit: int = 300) -> str:
    if len(text) <= limit:
        return text
    at = max(text.find(anchor), 0) if anchor else 0
    bounds = [m.start() + 1 for m in SENTENCE_END.finditer(text)]
    start = 0
    for b in bounds:
        if b <= at:
            start = b
    end = len(text)
    for b in bounds:
        if b > at + len(anchor):
            end = b
            break
    out = text[start:end].strip()
    if len(out) > limit:
        frm = int(max(0, min(at - start - limit / 2, len(out) - limit)))
        out = out[frm : frm + limit].strip()
    return out


def extract_links(
    soup: BeautifulSoup,
    url: str,
    scope: Tag | None,
    block_ordinal: dict[int, int],
    block_text: dict[int, str],
    crumbs: set[str],
) -> tuple[list[dict], list[dict]]:
    internal: dict[str, dict] = {}
    external: list[dict] = []
    passed_scope = False
    for el in soup.find_all("a", href=True):
        href = attr(el, "href")
        if not href:
            continue
        target = absolute(href, url)
        if not target:
            continue
        anchor = collapse(el.get_text())[:200]
        rel = attr(el, "rel") or None
        in_scope = inside(el, scope) if scope is not None else True
        if in_scope:
            passed_scope = True

        region = marked_region(el)
        if re.search(r"(^|\s)(next|prev|previous)(\s|$)", (rel or "").lower()):
            region = "pagination"
        if region is None and in_breadcrumb_trail(el, url, crumbs):
            region = "breadcrumb"
        if region is None and not in_scope:
            region = "footer" if passed_scope else "header"
        if region is None:
            region = "body"

        if not same_site(target, url):
            external.append({"url": target, "anchor": anchor, "rel": rel, "region": region})
            continue

        key = f"{region} {target}"
        seen = internal.get(key)
        if seen:
            seen["count"] += 1
            continue
        entry: dict[str, Any] = {
            "url": target,
            "anchor": anchor,
            "rel": rel,
            "region": region,
            "count": 1,
        }
        if region == "body":
            block = closest_block(el)
            ordinal = block_ordinal.get(id(block)) if block is not None else None
            if ordinal is not None:
                entry["ordinal"] = ordinal
                entry["context"] = sentence_context(block_text[id(block)], anchor)
        internal[key] = entry
    return list(internal.values()), external


def first_attr(soup: BeautifulSoup, name: str, attrs: dict) -> str | None:
    el = soup.find(name, attrs=attrs)
    return (
        attr(el, "content").strip() or None
        if isinstance(el, Tag) and has_attr(el, "content")
        else None
    )


def rel_has(el: Tag, value: str) -> bool:
    return value in attr(el, "rel").lower().split()


def analytics_present(soup: BeautifulSoup) -> bool:
    for el in soup.find_all("script"):
        src = attr(el, "src")
        if src and any(p.search(src) for p in GA_SCRIPT):
            return True
        if not src and any(p.search(el.get_text()) for p in GA_INLINE):
            return True
    return False


def mixed_content(soup: BeautifulSoup, url: str) -> bool:
    if not url.startswith("https://"):
        return False
    for tag, name in MIXED_SOURCES:
        if any(attr(el, name).startswith("http://") for el in soup.find_all(tag)):
            return True
    return any(
        attr(el, "href").startswith("http://") and rel_has(el, "stylesheet")
        for el in soup.find_all("link")
    )


def positive_number(value: str) -> float | None:
    try:
        n = float(value)
    except ValueError:
        return None
    return n if 0 < n < float("inf") else None


def page_images(soup: BeautifulSoup, url: str) -> list[dict]:
    images: list[dict] = []
    seen: set[str] = set()
    for el in soup.find_all("img"):
        if len(images) >= 100:
            break
        src = absolute(attr(el, "src"), url) if attr(el, "src") else None
        if not src or src in seen:
            continue
        seen.add(src)
        image: dict[str, Any] = {"src": src}
        if has_attr(el, "alt"):
            image["alt"] = attr(el, "alt").strip()
        width = positive_number(attr(el, "width"))
        height = positive_number(attr(el, "height"))
        if width:
            image["width"] = int(width) if width.is_integer() else width
        if height:
            image["height"] = int(height) if height.is_integer() else height
        images.append(image)
    return images


def read_blocks(
    soup: BeautifulSoup,
) -> tuple[Tag | None, list[str], dict[int, int], dict[int, str]]:
    for el in soup.find_all(["script", "style", "noscript", "template", "svg"]):
        el.decompose()

    scope = next(
        (
            el
            for el in (soup.find("main"), soup.find("article"))
            if el is not None and el.find(BLOCK_TAGS)
        ),
        None,
    )
    root = scope or soup.find("body") or soup
    blocks: list[str] = []
    block_ordinal: dict[int, int] = {}
    block_text: dict[int, str] = {}
    for el in root.find_all(BLOCK_TAGS):
        tag = (el.name or "p").lower()
        text = collapse(el.get_text())
        if not text:
            continue
        line = text
        if tag in HEADING_TAGS:
            line = f"{'#' * int(tag[1])} {text}"
        elif tag == "li":
            line = f"- {text}"
        elif tag in ("td", "th"):
            line = f"| {text}"
        block_ordinal[id(el)] = len(blocks)
        block_text[id(el)] = text
        blocks.append(line)
    return scope, blocks, block_ordinal, block_text


def static_body_text(html: str) -> str:
    _, blocks, _, _ = read_blocks(BeautifulSoup(html, "lxml"))
    return "\n".join(blocks)


def extract(html: str, url: str, status: int) -> dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")

    title_el = next((t for t in soup.find_all("title") if t.find_parent("svg") is None), None)
    title = title_el.get_text().strip() or None if title_el else None
    meta_description = first_attr(soup, "meta", {"name": "description"})
    canonical_el = next(
        (el for el in soup.find_all("link", href=True) if rel_has(el, "canonical")), None
    )
    canonical_href = attr(canonical_el, "href") if canonical_el else None
    robots_el = soup.find("meta", attrs={"name": "robots"})
    robots_directives = (
        attr(robots_el, "content")
        if isinstance(robots_el, Tag) and has_attr(robots_el, "content")
        else None
    )
    html_el = soup.find("html")
    lang = attr(html_el, "lang") if isinstance(html_el, Tag) and has_attr(html_el, "lang") else None
    viewport_meta = first_attr(soup, "meta", {"name": "viewport"})
    nosnippet_count = len(soup.find_all(attrs={"data-nosnippet": True}))

    social_tags = [
        el
        for el in soup.find_all("meta")
        if attr(el, "property").startswith("og:") or attr(el, "name").startswith("twitter:")
    ]
    social_meta: dict[str, str] = {}
    for el in social_tags:
        key = attr(el, "property") or attr(el, "name")
        content = attr(el, "content").strip()
        if not key or not content or key in social_meta:
            continue
        if re.match(r"^(og:image|og:url|twitter:image)", key):
            content = absolute(content, url) or content
        social_meta[key] = content

    hreflang: dict[str, str] = {}
    for el in soup.find_all("link", hreflang=True):
        if not rel_has(el, "alternate"):
            continue
        key = attr(el, "hreflang")
        href = attr(el, "href")
        if key and href:
            hreflang[key] = absolute(href, url) or href

    h1 = [t for t in (el.get_text().strip() for el in soup.find_all("h1")) if t]

    headings = []
    for i, el in enumerate(soup.find_all(HEADING_TAGS)):
        text = collapse(el.get_text())
        if text:
            headings.append({"level": int(el.name[1]), "text": text, "ordinal": i})

    nodes = ld_nodes(soup)
    schema_types: list[str] = []
    schema_nodes: list[dict] = []
    published_at: str | None = None
    modified_at: str | None = None
    for node in nodes:
        types = node_types(node)
        schema_types.extend(types)
        if types and len(schema_nodes) < 60:
            props = ld_props(node)
            values = ld_values(node)
            schema_nodes.extend({"type": t, **props, "values": values} for t in types)
        dated = any(t.lower() in DATED_TYPES for t in types)
        pub = ld_date(node.get("datePublished"))
        mod = ld_date(node.get("dateModified"))
        if pub and (dated or not published_at):
            published_at = pub
        if mod and (dated or not modified_at):
            modified_at = mod

    author_meta = soup.find("meta", attrs={"name": "author"})
    author_rel = next(
        (el for el in soup.find_all(attrs={"rel": True}) if rel_has(el, "author")), None
    )
    author = (
        attr(author_meta, "content")
        if isinstance(author_meta, Tag) and has_attr(author_meta, "content")
        else (author_rel.get_text().strip() if author_rel else "")
    )

    has_analytics = analytics_present(soup)
    has_mixed = mixed_content(soup, url)
    crumbs = breadcrumb_targets(nodes, url)

    scope, blocks, block_ordinal, block_text = read_blocks(soup)
    out_links, external_links = extract_links(soup, url, scope, block_ordinal, block_text, crumbs)
    images = page_images(soup, url)
    body_text = "\n".join(blocks)

    return {
        "url": url,
        "status": status,
        "title": title,
        "title_pixels": title_pixels(title),
        "meta_description": meta_description,
        "h1": h1,
        "headings": headings,
        "body_text": body_text,
        "out_links": out_links,
        "external_links": external_links,
        "canonical": (absolute(canonical_href, url) or canonical_href) if canonical_href else None,
        "robots_directives": robots_directives,
        "viewport_meta": viewport_meta,
        "nosnippet_count": nosnippet_count,
        "social_meta_count": len(social_tags),
        "social_meta": social_meta,
        "has_google_analytics": has_analytics,
        "lang": lang,
        "hreflang": hreflang,
        "schema_types": list(dict.fromkeys(schema_types)),
        "schema_nodes": schema_nodes,
        "author": author or None,
        "images": images,
        "published_at": published_at,
        "modified_at": modified_at,
        "word_count": len(body_text.split()),
        "mixed_content": has_mixed,
        "content_hash": sha(body_text),
    }


def article_format(facts: dict[str, Any]) -> str | None:
    path = urlsplit(facts["url"]).path.lower()
    types = [t.lower() for t in facts["schema_types"]]
    article = (
        any(t in types for t in ("article", "blogposting", "newsarticle"))
        or re.search(r"/(blog|news|article|post)/", path) is not None
    )
    return guess_format(facts) if article else None


def guess_format(facts: dict[str, Any]) -> str | None:
    t = (facts.get("title") or "").lower()
    if re.match(r"^how to|^how i\b", t):
        return "how-to"
    if re.match(r"^\d+\s", t):
        return "listicle"
    if re.search(r"\bvs\.?\b|\bcompared?\b", t):
        return "comparison"
    if "case study" in t:
        return "case study"
    return None


def shallow_reason(facts: dict[str, Any]) -> str | None:
    path = urlsplit(facts["url"]).path.lower()
    if re.search(r"/(privacy|terms|legal|cookie|disclaimer|refund)", path):
        return "legal"
    if re.search(r"[?&]page=\d+|/page/\d+", facts["url"]):
        return "pagination"
    if facts["word_count"] < 80:
        return "thin"
    return None
