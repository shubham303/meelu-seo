from collections import defaultdict
from difflib import SequenceMatcher
from itertools import combinations

import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession

from src.seo.cannibalization.constants import (
    DEFAULT_PAIR_LIMIT,
    DEFAULT_QUERY_LIMIT,
    DEFAULT_WINDOW_DAYS,
    MAX_PAIR_LIMIT,
    MAX_QUERY_LIMIT,
    MAX_WINDOW_DAYS,
    MIN_WINDOW_DAYS,
    NEAR_DUPLICATE_SIMILARITY,
    SIMILARITY_BLOCK,
)
from src.seo.cannibalization.repository import cannibalization
from src.seo.cannibalization.schemas import (
    CannibalizedQueriesResponse,
    CannibalizedQuery,
    DuplicatePage,
    DuplicatePair,
    IndexablePage,
    NearDuplicatesResponse,
)
from src.seo.site_search.repositories.site_page_index_status import site_page_index_statuses
from src.seo.site_search.repositories.site_search_daily import site_search_dailies, strip_slash
from src.site_pages.repositories.chunks import site_chunks
from src.site_pages.repositories.pages import site_pages
from src.sites.service import site_service

Pair = tuple[str, str]


def _bounded(value: int | None, default: int, low: int, high: int) -> int:
    return min(max(value if value is not None else default, low), high)


def _text_similarity(a: str | None, b: str | None) -> float:
    left = " ".join((a or "").lower().split())
    right = " ".join((b or "").lower().split())
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, left, right).ratio()


def _first_h1(page: IndexablePage) -> str | None:
    return next((h.strip() for h in page.h1 if h and h.strip()), None)


def _pair(a: str, b: str) -> Pair:
    return (a, b) if a < b else (b, a)


def _exact_pairs(pages: list[IndexablePage]) -> set[Pair]:
    by_hash: dict[str, list[str]] = defaultdict(list)
    for page in pages:
        if page.content_hash:
            by_hash[page.content_hash].append(page.id)
    return {_pair(a, b) for ids in by_hash.values() for a, b in combinations(ids, 2)}


def _near_pairs(
    ids: list[str], vectors: list[list[float]], exact: set[Pair], keep: int
) -> tuple[int, list[tuple[float, Pair]]]:
    if len(ids) < 2:
        return 0, []
    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.where(norms == 0, 1, norms)
    total = 0
    found: list[tuple[float, Pair]] = []
    for start in range(0, len(ids), SIMILARITY_BLOCK):
        block = matrix[start : start + SIMILARITY_BLOCK] @ matrix.T
        rows, cols = np.nonzero(block >= NEAR_DUPLICATE_SIMILARITY)
        for r, c in zip(rows.tolist(), cols.tolist(), strict=True):
            i = start + r
            if c <= i:
                continue
            pair = _pair(ids[i], ids[c])
            if pair in exact:
                continue
            total += 1
            found.append((float(block[r, c]), pair))
        if len(found) > keep * 4:
            found.sort(key=lambda item: -item[0])
            del found[keep:]
    found.sort(key=lambda item: -item[0])
    return total, found[:keep]


class CannibalizationService:
    async def queries(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        days: int | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> CannibalizedQueriesResponse:
        await site_service.get(db, user_id, site_id)
        span = _bounded(days, DEFAULT_WINDOW_DAYS, MIN_WINDOW_DAYS, MAX_WINDOW_DAYS)
        cov = await site_search_dailies.coverage(db, site_id)
        if not cov.last_day:
            return CannibalizedQueriesResponse(has_data=False, days=span, total=0, rows=[])
        rollup = await cannibalization.cannibalized_queries(
            db,
            site_id,
            cov.last_day,
            span,
            search=search.strip() if search and search.strip() else None,
            limit=_bounded(limit, DEFAULT_QUERY_LIMIT, 1, MAX_QUERY_LIMIT),
            offset=max(offset or 0, 0),
        )
        return CannibalizedQueriesResponse(
            has_data=True,
            last_day=cov.last_day,
            days=span,
            total=rollup.total,
            rows=await self._with_page_ids(db, site_id, rollup.rows),
        )

    async def _with_page_ids(
        self, db: AsyncSession, site_id: str, rows: list[CannibalizedQuery]
    ) -> list[CannibalizedQuery]:
        urls = list(dict.fromkeys(p.page for r in rows for p in r.pages))
        found = await site_pages.list_by_urls(db, site_id, urls, strip_trailing_slash=True)
        by_url = {}
        for page in found:
            by_url.setdefault(strip_slash(page.url), page)
        for row in rows:
            for competing in row.pages:
                page = by_url.get(strip_slash(competing.page))
                if page is not None:
                    competing.page_id = page.id
                    competing.title = page.title
        return rows

    async def near_duplicates(
        self, db: AsyncSession, user_id: str, site_id: str, limit: int | None = None
    ) -> NearDuplicatesResponse:
        await site_service.get(db, user_id, site_id)
        keep = _bounded(limit, DEFAULT_PAIR_LIMIT, 1, MAX_PAIR_LIMIT)
        pages = await cannibalization.indexable_pages(db, site_id)
        by_id = {p.id: p for p in pages}
        vectors = await site_chunks.page_vectors(db, site_id)
        embedded = [p.id for p in pages if p.id in vectors]

        exact = _exact_pairs(pages)
        near_total, near = _near_pairs(embedded, [vectors[i] for i in embedded], exact, keep)
        near_rows = [("near", similarity, pair) for similarity, pair in near]
        exact_rows = [("exact", 1.0, pair) for pair in sorted(exact)]
        exact_room = max(keep - len(near_rows), (keep + 1) // 2)
        ranked: list[tuple[str, float, Pair]] = (exact_rows[:exact_room] + near_rows)[:keep]

        involved = list({page_id for _, _, pair in ranked for page_id in pair})
        statuses = {
            s.page_id: s
            for s in await site_page_index_statuses.list_by_page_ids(db, site_id, involved)
        }

        def side(page_id: str) -> DuplicatePage:
            page = by_id[page_id]
            status = statuses.get(page_id)
            return DuplicatePage(
                page_id=page.id,
                url=page.url,
                title=page.title,
                h1=_first_h1(page),
                word_count=page.word_count,
                inlinks=page.inlinks,
                canonical="self" if page.canonical else "none",
                index_state=status.index_state if status else None,
                google_canonical=status.google_canonical if status else None,
            )

        rows = []
        for kind, similarity, (left, right) in ranked:
            a, b = by_id[left], by_id[right]
            if b.inlinks > a.inlinks:
                a, b = b, a
            h1_a, h1_b = _first_h1(a), _first_h1(b)
            rows.append(
                DuplicatePair(
                    kind=kind,
                    similarity=round(similarity, 4),
                    title_similarity=round(_text_similarity(a.title, b.title), 4),
                    same_h1=bool(h1_a) and (h1_a or "").lower() == (h1_b or "").lower(),
                    a=side(a.id),
                    b=side(b.id),
                )
            )
        return NearDuplicatesResponse(
            pages_checked=len(pages),
            pages_embedded=len(embedded),
            threshold=NEAR_DUPLICATE_SIMILARITY,
            total=len(exact) + near_total,
            rows=rows,
        )


cannibalization_service = CannibalizationService()
