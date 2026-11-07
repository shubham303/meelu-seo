import re
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup

from src.crawler_worker.extract import sha
from src.crawler_worker.fetching import USER_AGENT, CrawlHttp, now_iso, pool
from src.crawler_worker.public_address import PrivateAddressError
from src.crawler_worker.urls import origin_of

AI_PROBE_AGENTS = (
    ("OAI-SearchBot", "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)"),
    ("ChatGPT-User", "Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)"),
    (
        "Claude-SearchBot",
        "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://www.anthropic.com/claude-searchbot)",
    ),
    ("Claude-User", "Mozilla/5.0 (compatible; Claude-User/1.0; +Claude-User@anthropic.com)"),
    (
        "PerplexityBot",
        "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    ),
    (
        "Perplexity-User",
        "Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)",
    ),
    (
        "Applebot",
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_5) AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "Version/13.1.1 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)"
        ),
    ),
    (
        "Amazonbot",
        "Mozilla/5.0 (compatible; Amazonbot/0.1; +https://developer.amazon.com/support/amazonbot)",
    ),
)

REFUSAL = frozenset({401, 403, 405, 418, 429, 451})
CHALLENGE = re.compile(
    r"(just a moment|checking your browser|enable javascript and cookies|cf[-_]browser[-_]verification"
    r"|cf[-_]chl|attention required|access denied|request unsuccessful|are you a robot)",
    re.IGNORECASE,
)
SHRUNK = 0.4
MIN_COMPARABLE_BYTES = 1000
SAMPLE_PATH = re.compile(r"^/[a-z0-9][a-z0-9\-/_.]*$")
MIN_COMPARABLE_TEXT = 200


async def _read_as(http: CrawlHttp, url: str, ua: str) -> dict | None:
    try:
        res = await http.follow(
            "GET",
            url,
            headers={"user-agent": ua, "accept": "text/html"},
            timeout=15.0,
            with_token=False,
        )
    except (httpx.HTTPError, PrivateAddressError):
        return None
    text = res.text
    return {"status": res.status_code, "bytes": len(text.encode()), "text": text}


def _judge_access(baseline: dict, result: dict | None) -> tuple[str, str]:
    if not result:
        return "unknown", "could not be reached"
    if baseline["status"] != 200:
        return "unknown", "nothing to compare against"
    if result["status"] in REFUSAL:
        return "blocked", f"was refused with HTTP {result['status']}"
    if result["status"] >= 400:
        return (
            "blocked",
            f"got HTTP {result['status']} from a page that answers 200 for an ordinary crawler",
        )
    if CHALLENGE.search(result["text"][:4000]):
        return "blocked", "was served a bot challenge instead of the home page"
    if baseline["bytes"] >= MIN_COMPARABLE_BYTES and result["bytes"] < baseline["bytes"] * SHRUNK:
        share = round(result["bytes"] / baseline["bytes"] * 100)
        return "blocked", f"was served a page {share}% the size of the one an ordinary crawler gets"
    return "allowed", ""


async def probe_crawler_access(http: CrawlHttp, origin: str) -> dict:
    url = urljoin(origin, "/")
    checked_at = now_iso()
    baseline = await _read_as(http, url, USER_AGENT) or {"status": None, "bytes": None, "text": ""}
    results = await pool(list(AI_PROBE_AGENTS), 4, lambda a: _read_as(http, url, a[1]))
    agents = []
    for (agent, _), result in zip(AI_PROBE_AGENTS, results, strict=True):
        verdict, reason = _judge_access(baseline, result)
        entry = {
            "agent": agent,
            "status": result["status"] if result else None,
            "bytes": result["bytes"] if result else None,
            "verdict": verdict,
        }
        if reason:
            entry["reason"] = reason
        agents.append(entry)
    return {
        "checkedAt": checked_at,
        "url": url,
        "baseline": {"status": baseline["status"], "bytes": baseline["bytes"]},
        "agents": agents,
    }


def _page_facts(html: str, url: str) -> tuple[str | None, str | None]:
    soup = BeautifulSoup(html, "lxml")
    link = next(
        (
            el
            for el in soup.find_all("link", href=True)
            if "canonical" in " ".join(el.get("rel") or []).lower()
        ),
        None,
    )
    canonical = urljoin(url, str(link["href"]).strip()).split("#", 1)[0] if link else None
    for el in soup.find_all(["script", "style", "noscript", "template"]):
        el.decompose()
    body = soup.find("body")
    text = re.sub(r"\s+", " ", body.get_text() if body else "").strip()
    return canonical, sha(text) if len(text) >= MIN_COMPARABLE_TEXT else None


async def _read_variant(http: CrawlHttp, url: str) -> dict:
    res = await http.fetch_page(url)
    hops = len(res.chain)
    if res.error or res.loop or res.too_many_hops:
        return {
            "url": url,
            "failed": True,
            "status": None,
            "hops": hops,
            "finalUrl": None,
            "canonical": None,
            "fingerprint": None,
        }
    final = res.final_url or url
    canonical, fingerprint = _page_facts(res.html, final) if res.html else (None, None)
    return {
        "url": url,
        "failed": False,
        "status": res.status,
        "hops": hops,
        "finalUrl": final,
        "canonical": canonical,
        "fingerprint": fingerprint,
    }


def _same_target(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    x, y = urlsplit(a), urlsplit(b)
    return (
        x.scheme == y.scheme
        and x.netloc.lower() == y.netloc.lower()
        and (x.path or "/") == (y.path or "/")
        and x.query == y.query
    )


def _judge_variant(baseline: dict, variant: dict, target: str) -> str:
    if variant["failed"] or variant["status"] is None:
        return "unknown"
    if variant["hops"] > 0:
        return "redirects" if _same_target(variant["finalUrl"], target) else "elsewhere"
    if variant["status"] >= 400:
        return "absent"
    if variant["status"] != 200 or not variant["fingerprint"]:
        return "unknown"
    if variant["fingerprint"] != baseline["fingerprint"]:
        return "distinct"
    return "canonicalised" if _same_target(variant["canonical"], target) else "duplicate"


def _usable(probe: dict | None) -> bool:
    return (
        bool(probe)
        and not probe["failed"]
        and probe["status"] == 200
        and bool(probe["fingerprint"])
    )


def _toggle_www(host: str) -> str:
    return host[4:] if host.startswith("www.") else f"www.{host}"


def _sample_url(worklist: list[str], preferred_origin: str) -> str | None:
    paths = []
    for raw in worklist:
        u = urlsplit(raw)
        if u.query:
            continue
        path = u.path
        if len(path) < 2 or path.endswith("/"):
            continue
        if not SAMPLE_PATH.match(path) or not re.search(r"[a-z]", path):
            continue
        paths.append(path)
    paths.sort(key=lambda p: (len(p.split("/")), len(p), p))
    return urljoin(preferred_origin, paths[0]) if paths else None


def _uppercased(url: str) -> str | None:
    u = urlsplit(url)
    upper = u.path.upper()
    if upper == u.path:
        return None
    return urlunsplit((u.scheme, u.netloc, upper, u.query, ""))


async def probe_host_variants(http: CrawlHttp, origin: str, worklist: list[str]) -> dict:
    checked_at = now_iso()
    home = await _read_variant(http, urljoin(origin, "/"))
    preferred_origin = origin_of(home["finalUrl"] or origin)
    preferred = f"{preferred_origin}/"
    if not _usable(home):
        return {"checkedAt": checked_at, "preferred": preferred, "sample": None, "variants": []}

    pref = urlsplit(preferred)
    planned = []
    if pref.scheme == "https":
        planned.append(
            {
                "kind": "scheme",
                "url": f"http://{pref.netloc}/",
                "target": preferred,
                "baseline": home,
            }
        )
    other_origin = f"{pref.scheme}://{_toggle_www(pref.netloc)}"
    planned.append(
        {"kind": "host", "url": f"{other_origin}/", "target": preferred, "baseline": home}
    )

    sample = _sample_url(worklist, preferred_origin)
    sample_home = await _read_variant(http, sample) if sample else None
    if sample:
        planned.append(
            {
                "kind": "host-path",
                "url": urljoin(other_origin, urlsplit(sample).path),
                "target": sample,
                "baseline": sample_home or home,
            }
        )
    if sample and _usable(sample_home) and sample_home["hops"] == 0:
        planned.append(
            {
                "kind": "trailing-slash",
                "url": f"{sample}/",
                "target": sample,
                "baseline": sample_home,
            }
        )
        upper = _uppercased(sample)
        if upper:
            planned.append(
                {"kind": "case", "url": upper, "target": sample, "baseline": sample_home}
            )

    results = await pool(planned, 4, lambda p: _read_variant(http, p["url"]))
    return {
        "checkedAt": checked_at,
        "preferred": preferred,
        "sample": sample,
        "variants": [
            {
                "kind": plan["kind"],
                "url": plan["url"],
                "target": plan["target"],
                "verdict": _judge_variant(plan["baseline"], result, plan["target"]),
                "status": result["status"],
                "hops": result["hops"],
                "finalUrl": result["finalUrl"],
                "canonical": result["canonical"],
            }
            for plan, result in zip(planned, results, strict=True)
        ],
    }
