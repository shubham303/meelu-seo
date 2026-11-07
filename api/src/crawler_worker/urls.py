import re
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

TRACKING = frozenset(
    {"gclid", "fbclid", "msclkid", "mc_cid", "mc_eid", "igshid", "ref", "_hsenc", "_hsmi"}
)

BINARY = re.compile(
    r"\.(pdf|jpe?g|png|gif|webp|svg|ico|zip|gz|mp4|mp3|wav|css|js|xml|json|woff2?)$", re.IGNORECASE
)


def _strip_slash(path: str) -> str:
    return path[:-1] if len(path) > 1 and path.endswith("/") else path


def normalise(url: str) -> str:
    try:
        parts = urlsplit(url)
        if not parts.scheme or not parts.netloc:
            return url
        query = sorted(
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not k.startswith("utm_") and k not in TRACKING
        )
        netloc = parts.netloc.lower()
        path = _strip_slash(parts.path or "/")
        return urlunsplit((parts.scheme.lower(), netloc, path, urlencode(query), ""))
    except ValueError:
        return url


def absolute(href: str, base: str) -> str | None:
    try:
        joined = urljoin(base, href.strip())
        parts = urlsplit(joined)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    if parts.path.startswith("/cdn-cgi/"):
        return None
    path = _strip_slash(parts.path or "/")
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


def hostname(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def site_host(url: str) -> str:
    host = hostname(url)
    return host.removeprefix("www.")


def same_site(url: str, other: str) -> bool:
    host = site_host(url)
    return bool(host) and host == site_host(other)


def same_host(url: str, other: str) -> bool:
    host = hostname(url)
    return bool(host) and host == hostname(other)


def other_host_form(url: str, other: str) -> bool:
    return not same_host(url, other) and same_site(url, other)


def on_origin(url: str, origin: str) -> str:
    if not other_host_form(url, origin):
        return url
    moved = urlsplit(url)
    target = urlsplit(origin)
    return urlunsplit((target.scheme, target.netloc, moved.path, moved.query, moved.fragment))


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def repeats_segments(url: str) -> bool:
    try:
        counts: dict[str, int] = {}
        for seg in (s for s in urlsplit(url).path.split("/") if s):
            counts[seg] = counts.get(seg, 0) + 1
            if counts[seg] >= 3:
                return True
        return False
    except ValueError:
        return False


def crawlable(url: str) -> bool:
    return not BINARY.search(urlsplit(url).path) and not repeats_segments(url)
