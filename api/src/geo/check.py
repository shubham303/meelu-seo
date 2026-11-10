import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.credits.service import InsufficientCreditsError
from src.embed_worker.search.schemas import SearchHit
from src.embed_worker.search.service import RRF_K, page_search_service
from src.geo.models.check import GeoCheck
from src.geo.prompts import (
    ADVICE,
    COMPARE,
    COMPARE_SCHEMA,
    JUDGE_PAGE,
    JUDGE_PAGE_SCHEMA,
    UNDERSTAND,
    UNDERSTAND_SCHEMA,
)
from src.geo.repositories.checks import geo_checks
from src.geo.repositories.queries import geo_queries
from src.geo.schemas import (
    CANDIDATE_PAGES,
    GOOD_POSITION,
    INTENTS,
    POINT_STATUSES,
    SEARCH_POOL,
)
from src.providers.errors import ProviderError, ProviderRequestError
from src.providers.json_data_extractor.service import json_data_extractor
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.providers.seo_data.shape import own_domain
from src.seo.market import location_code
from src.seo.site_search.repositories.site_search_daily import strip_slash
from src.seo.site_search.repositories.site_search_page_daily import site_search_pages
from src.site_pages.repositories.pages import site_pages
from src.site_pages.schemas.llm_extraction import PendingPageRecord
from src.sites.repository import sites

log = get_logger()

POINT_WEIGHT = {"answers": 1.0, "partly": 0.5, "missing": 0.0}
PLATFORMS = ("chat_gpt", "claude", "ai_overview")
PICKED_REASON = "Picked by you for this question."


class CheckAborted(Exception):
    pass


def page_data(page: PendingPageRecord) -> dict[str, Any]:
    return {
        "url": page.url,
        "title": page.title,
        "h1": page.h1,
        "metaDescription": page.meta_description,
        "body": page.body_text or "",
    }


def clean_points(raw: Any) -> list[str]:
    seen: dict[str, None] = {}
    for item in raw or []:
        point = " ".join(str(item or "").split())
        if point:
            seen[point] = None
    return list(seen)


def judged_points(points: list[str], raw: Any) -> list[dict[str, Any]]:
    by_text = {" ".join(str((r or {}).get("point") or "").split()): r for r in raw or [] if r}
    ordered = list(raw or [])
    out = []
    for i, point in enumerate(points):
        found = by_text.get(point) or (ordered[i] if i < len(ordered) else None) or {}
        status = found.get("status") if found.get("status") in POINT_STATUSES else "missing"
        evidence = str(found.get("evidence") or "").strip()
        out.append(
            {
                "point": point,
                "status": status,
                "evidence": evidence if status != "missing" and evidence else None,
            }
        )
    return out


def coverage(points: list[dict[str, Any]]) -> float:
    if not points:
        return 0.0
    return round(sum(POINT_WEIGHT[p["status"]] for p in points) / len(points), 3)


def verdict_of(best: dict[str, Any] | None, position: float | None) -> str:
    if best is None or all(p["status"] == "missing" for p in best["points"]):
        return "no_page"
    if any(p["status"] != "answers" for p in best["points"]):
        return "partial"
    if position is not None and position <= GOOD_POSITION:
        return "covered"
    return "low_rank"


def host_of(url: str) -> str:
    return own_domain(urlparse(url).netloc)


def page_key(url: str) -> tuple[str, str]:
    parsed = urlparse(url)
    return own_domain(parsed.netloc), parsed.path.rstrip("/")


def same_page(a: str, b: str) -> bool:
    return page_key(a) == page_key(b)


def cited_urls(citations: list[dict[str, Any]], domain: str) -> list[str]:
    if not domain:
        return []
    seen: dict[tuple[str, str], str] = {}
    for c in citations:
        url = str(c.get("url") or "")
        host = host_of(url)
        if host == domain or host.endswith("." + domain):
            parsed = urlparse(url)
            seen.setdefault(page_key(url), f"{parsed.scheme}://{parsed.netloc}{parsed.path}")
    return list(seen.values())


@dataclass
class Candidate:
    page: PendingPageRecord
    source: str
    reason: str


def rank_hits(hits: list[SearchHit], reranked: bool) -> list[tuple[SearchHit, int | None]]:
    by_score = sorted(hits, key=lambda h: -h.score)
    score_place = {h.page_id: i for i, h in enumerate(by_score, start=1)}
    if not reranked:
        return [(h, None) for h in by_score]
    rerank_place = {h.page_id: i for i, h in enumerate(hits, start=1)}

    def fused(h: SearchHit) -> float:
        return 1.0 / (RRF_K + score_place[h.page_id]) + 1.0 / (RRF_K + rerank_place[h.page_id])

    ordered = sorted(hits, key=lambda h: (-fused(h), score_place[h.page_id]))
    return [(h, rerank_place[h.page_id]) for h in ordered]


def search_reason(place: int, total: int, hit: SearchHit, rerank_place: int | None) -> str:
    parts = []
    if hit.similarity is not None:
        parts.append(f"meaning match {hit.similarity:.2f}")
    parts.append(f"keyword rank {hit.keyword_rank}" if hit.keyword_rank else "no keyword match")
    if rerank_place is not None:
        parts.append(f"rerank #{rerank_place}")
    return f"Site search #{place} of {total}: {', '.join(parts)}."


def reused_judgments(
    reused: GeoCheck | None, points: list[str]
) -> dict[tuple[str, str | None], list[dict[str, Any]]]:
    if reused is None:
        return {}
    out = {}
    for page in reused.pages or []:
        judged = page.get("points") or []
        if page.get("contentHash") and [p.get("point") for p in judged] == points:
            out[(page["pageId"], page["contentHash"])] = judged
    return out


class Progress:
    def __init__(self, check_id: str) -> None:
        self.check_id = check_id
        self.values: dict[str, Any] = {"pages_judged": 0, "answers_fetched": 0}
        self.lock = asyncio.Lock()

    async def set(self, **values: Any) -> None:
        async with self.lock:
            self.values.update(values)
            await self.save()

    async def bump(self, key: str) -> None:
        async with self.lock:
            self.values[key] += 1
            await self.save()

    async def save(self) -> None:
        async with unit_of_work() as db:
            await geo_checks.update(db, self.check_id, {"progress": dict(self.values)})


class GeoChecker:
    async def run(self, user_id: str, site_id: str, check_id: str) -> None:
        caller = Caller(user_id=user_id, site_id=site_id)
        try:
            values = await self.evaluate(caller, check_id)
            values.update(status="done", error=None)
        except (CheckAborted, ProviderError, InsufficientCreditsError) as exc:
            values = {"status": "error", "error": str(exc)}
        except Exception as exc:
            log.exception("geo.check.crashed", check_id=check_id)
            values = {"status": "error", "error": f"The check failed: {exc}"}
        values["finished_at"] = datetime.now(UTC)
        async with unit_of_work() as db:
            await geo_checks.finish_running(db, check_id, values)

    async def evaluate(self, caller: Caller, check_id: str) -> dict[str, Any]:
        site_id = caller.site_id
        assert site_id is not None
        progress = Progress(check_id)
        await progress.set(stage="pages")
        async with unit_of_work() as db:
            check = await geo_checks.get(db, site_id, check_id)
            if check is None:
                raise CheckAborted("The check no longer exists.")
            query = await geo_queries.get(db, site_id, check.query_id)
            if query is None:
                raise CheckAborted("The question was removed.")
            site = await sites.get(db, caller.user_id, site_id)
            if site is None:
                raise CheckAborted("The website was removed.")
            question = query.text
            domain = own_domain(site.domain)
            country = (site.markets or [None])[0]
            reused = (
                await geo_checks.get(db, site_id, check.reused_from_id)
                if check.reused_from_id
                else None
            )
            candidates = await self.candidates(db, site_id, question, query.page_id)

        await progress.set(stage="question", pages_found=len(candidates))
        if reused is not None and reused.required_points:
            intent = reused.intent or "informational"
            points = list(reused.required_points)
        else:
            reused = None
            understood = await self.understand(caller, question)
            intent = understood["intent"]
            points = understood["points"]
        await progress.set(stage="judge", points=len(points))
        earlier = reused_judgments(reused, points)

        async def judge_one(candidate: Candidate) -> list[dict[str, Any]]:
            page = candidate.page
            kept = earlier.get((page.id, page.content_hash))
            judged_page = kept or await self.judge(caller, question, intent, points, page)
            await progress.bump("pages_judged")
            return judged_page

        async def answers_for() -> list[dict[str, Any]]:
            kept = [
                dict(a)
                for a in (reused.ai_answers if reused is not None else [])
                if a.get("platform") in PLATFORMS and not a.get("error")
            ]
            await progress.set(answers_fetched=len(kept))
            have = {a["platform"] for a in kept}
            missing = [p for p in PLATFORMS if p not in have]
            fresh = await self.ai_answers(
                caller, question, country, site.language, missing, progress
            )
            return sorted(kept + fresh, key=lambda a: PLATFORMS.index(a["platform"]))

        judged, answers = await asyncio.gather(
            asyncio.gather(*(judge_one(c) for c in candidates)),
            answers_for(),
        )
        for answer in answers:
            answer["citedUrls"] = cited_urls(answer.get("citations") or [], domain)
            answer["citedUs"] = bool(answer["citedUrls"])

        async with unit_of_work() as db:
            positions = await site_search_pages.page_positions(
                db, site_id, [c.page.url for c in candidates]
            )

        pages = []
        for candidate, page_points in zip(candidates, judged, strict=True):
            page = candidate.page
            hit = positions.get(strip_slash(page.url))
            position = round(hit[0], 1) if hit else None
            entry = {
                "pageId": page.id,
                "url": page.url,
                "title": page.title,
                "contentHash": page.content_hash,
                "source": candidate.source,
                "reason": candidate.reason,
                "coverage": coverage(page_points),
                "position": position,
                "points": page_points,
                "citedBy": [
                    a["platform"]
                    for a in answers
                    if any(same_page(u, page.url) for u in a["citedUrls"])
                ],
            }
            entry["verdict"] = verdict_of(entry, position)
            pages.append(entry)
        pages.sort(key=lambda p: (p["source"] != "picked", -p["coverage"]))

        main = pages[0] if pages and pages[0]["source"] == "picked" else None
        if main is None and pages and pages[0]["coverage"] > 0:
            main = pages[0]
        main_page = next((c.page for c in candidates if main and c.page.id == main["pageId"]), None)
        position = main["position"] if main else None
        verdict = main["verdict"] if main else "no_page"

        await progress.set(stage="compare")
        compared = await self.compare(
            caller, question, intent, points, main_page, position, verdict, answers
        )
        by_platform = {a.get("platform"): a for a in compared.get("answers") or [] if a}
        for answer in answers:
            judged_answer = by_platform.get(answer["platform"]) or {}
            answer["covers"] = clean_points(judged_answer.get("covers"))
            answer["misses"] = clean_points(judged_answer.get("misses"))

        return {
            "intent": intent,
            "required_points": points,
            "verdict": verdict,
            "page_id": main["pageId"] if main else None,
            "page_url": main["url"] if main else None,
            "position": position,
            "pages": pages,
            "ai_answers": answers,
            "page_adds": clean_points(compared.get("pageAdds")) if main else [],
            "suggestion": str(compared.get("suggestion") or "").strip() or ADVICE[verdict],
            "model": compared.get("model"),
        }

    async def candidates(
        self, db: AsyncSession, site_id: str, question: str, picked_id: str | None
    ) -> list[Candidate]:
        found = await page_search_service.search_from_query(
            db, site_id, question, limit=SEARCH_POOL
        )
        ranked = rank_hits(found.hits, found.reranked)
        ids = [h.page_id for h, _ in ranked]
        if picked_id:
            ids.append(picked_id)
        records = {p.id: p for p in await site_pages.pending_records_by_ids(db, site_id, ids)}
        picked = []
        if picked_id and picked_id in records and records[picked_id].body_text:
            picked.append(Candidate(records[picked_id], "picked", PICKED_REASON))
        found_pages: list[Candidate] = []
        for place, (hit, rerank_place) in enumerate(ranked, start=1):
            page = records.get(hit.page_id)
            if page is None or not page.body_text or hit.page_id == picked_id:
                continue
            reason = search_reason(place, len(ranked), hit, rerank_place)
            found_pages.append(Candidate(page, "search", reason))
            if len(found_pages) == CANDIDATE_PAGES:
                break
        return picked + found_pages

    async def understand(self, caller: Caller, question: str) -> dict[str, Any]:
        result = await json_data_extractor.extract(
            caller, {"geo": "understand"}, UNDERSTAND, {"question": question}, UNDERSTAND_SCHEMA
        )
        body = result.get("result") or {}
        intent = body.get("intent") if body.get("intent") in INTENTS else "informational"
        points = clean_points(body.get("points"))
        if not points:
            raise CheckAborted("The model could not tell what the question asks for.")
        return {"intent": intent, "points": points}

    async def judge(
        self,
        caller: Caller,
        question: str,
        intent: str,
        points: list[str],
        page: PendingPageRecord,
    ) -> list[dict[str, Any]]:
        result = await json_data_extractor.extract(
            caller,
            {"geo": "judge", "pageId": page.id, "contentHash": page.content_hash},
            JUDGE_PAGE,
            {"question": question, "intent": intent, "points": points, "page": page_data(page)},
            JUDGE_PAGE_SCHEMA,
        )
        return judged_points(points, (result.get("result") or {}).get("points"))

    async def ai_answers(
        self,
        caller: Caller,
        question: str,
        country: str | None,
        language: str | None,
        platforms: list[str],
        progress: Progress,
    ) -> list[dict[str, Any]]:
        location = None
        if country:
            try:
                location = location_code(country)
            except (AttributeError, LookupError, ValueError):
                location = None

        async def fetch(platform: str) -> dict[str, Any]:
            if platform == "ai_overview":
                return await seo_data.ai_overview(caller, question, location, language)
            return {"shown": True, **await seo_data.ai_answer(caller, platform, question, country)}

        async def one(platform: str) -> dict[str, Any]:
            answer = await attempt(platform)
            await progress.bump("answers_fetched")
            return answer

        async def attempt(platform: str) -> dict[str, Any]:
            try:
                try:
                    got = await fetch(platform)
                except ProviderRequestError:
                    got = await fetch(platform)
            except InsufficientCreditsError:
                raise
            except ProviderError as exc:
                return {
                    "platform": platform,
                    "fetchedAt": datetime.now(UTC).isoformat(),
                    "shown": False,
                    "text": "",
                    "citations": [],
                    "error": str(exc),
                }
            shown = bool(got.get("shown")) and bool(got.get("text"))
            return {
                "platform": platform,
                "fetchedAt": datetime.now(UTC).isoformat(),
                "shown": shown,
                "text": got.get("text") or "",
                "citations": got.get("citations") or [],
                "error": None,
            }

        return list(await asyncio.gather(*(one(p) for p in platforms)))

    async def compare(
        self,
        caller: Caller,
        question: str,
        intent: str,
        points: list[str],
        page: PendingPageRecord | None,
        position: float | None,
        verdict: str,
        answers: list[dict[str, Any]],
    ) -> dict[str, Any]:
        data = {
            "question": question,
            "intent": intent,
            "points": points,
            "page": page_data(page) if page is not None else None,
            "position": position,
            "verdict": verdict,
            "advice": ADVICE[verdict],
            "answers": [
                {"platform": a["platform"], "text": a["text"]} for a in answers if a["shown"]
            ],
        }
        result = await json_data_extractor.extract(
            caller, {"geo": "compare"}, COMPARE, data, COMPARE_SCHEMA
        )
        return {**(result.get("result") or {}), "model": result.get("model")}


geo_checker = GeoChecker()
