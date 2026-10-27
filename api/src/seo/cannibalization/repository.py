from datetime import date
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.seo.cannibalization.constants import (
    DEEP_WEIGHT,
    FIRST_PAGE_POSITION,
    FIRST_PAGE_WEIGHT,
    MIN_PAGE_IMPRESSIONS,
    MIN_PAGE_SHARE,
    MIN_QUERY_IMPRESSIONS,
    SECOND_PAGE_POSITION,
    SECOND_PAGE_WEIGHT,
)
from src.seo.cannibalization.schemas import (
    CannibalizedQuery,
    CannibalizedQueryRollup,
    CompetingPage,
    IndexablePage,
)
from src.site_pages.models.site_page import SitePage
from src.site_pages.repositories.pages import CANONICAL_TARGET

CANNIBALIZED_QUERIES_SQL = """
    with per_page as (
      select query,
             regexp_replace(page, '/+$', '') as page,
             sum(clicks)::bigint as clicks,
             sum(impressions)::bigint as impressions,
             sum(position * impressions) / nullif(sum(impressions), 0) as position
        from site_search_daily
       where site_id = :site_id and day > :last_day - :span {search}
       group by 1, 2
    ),
    totals as (
      select query, sum(impressions) as all_impressions
        from per_page
       group by query
      having sum(impressions) >= :min_query_impressions
    ),
    kept as (
      select p.*
        from per_page p
        join totals t using (query)
       where p.impressions >= greatest(:min_page_impressions, t.all_impressions * :min_share)
    ),
    grouped as (
      select query,
             sum(clicks)::bigint as clicks,
             sum(impressions)::bigint as impressions,
             sum(position * impressions) / nullif(sum(impressions), 0) as position,
             1 - max(impressions)::float / nullif(sum(impressions), 0) as split,
             jsonb_agg(
               jsonb_build_object(
                 'page', page, 'clicks', clicks, 'impressions', impressions, 'position', position
               )
               order by impressions desc, clicks desc, page
             ) as pages
        from kept
       group by query
      having count(*) >= 2
    ),
    scored as (
      select *,
             impressions * split * case
               when position <= :first_page then :first_weight
               when position <= :second_page then :second_weight
               else :deep_weight
             end as score
        from grouped
    )
    select query, clicks, impressions, position, split, score, pages,
           count(*) over () as total
      from scored
     order by score desc, impressions desc, query
     limit :limit offset :offset
"""


def _competing(raw: dict[str, Any], clicks: int, impressions: int) -> CompetingPage:
    page_clicks = int(raw["clicks"] or 0)
    page_impressions = int(raw["impressions"] or 0)
    position = raw.get("position")
    return CompetingPage(
        page=raw["page"],
        clicks=page_clicks,
        impressions=page_impressions,
        position=float(position) if position is not None else None,
        click_share=page_clicks / clicks if clicks > 0 else None,
        impression_share=page_impressions / impressions if impressions > 0 else 0.0,
    )


class CannibalizationRepository:
    async def cannibalized_queries(
        self,
        db: AsyncSession,
        site_id: str,
        last_day: str,
        days: int,
        search: str | None,
        limit: int,
        offset: int,
    ) -> CannibalizedQueryRollup:
        params: dict[str, Any] = {
            "site_id": site_id,
            "last_day": date.fromisoformat(last_day),
            "span": days,
            "min_query_impressions": MIN_QUERY_IMPRESSIONS,
            "min_page_impressions": MIN_PAGE_IMPRESSIONS,
            "min_share": MIN_PAGE_SHARE,
            "first_page": FIRST_PAGE_POSITION,
            "second_page": SECOND_PAGE_POSITION,
            "first_weight": FIRST_PAGE_WEIGHT,
            "second_weight": SECOND_PAGE_WEIGHT,
            "deep_weight": DEEP_WEIGHT,
            "limit": limit,
            "offset": offset,
        }
        search_filter = ""
        if search:
            search_filter = "and query ilike :search"
            params["search"] = f"%{search}%"
        rows = (
            (await db.execute(text(CANNIBALIZED_QUERIES_SQL.format(search=search_filter)), params))
            .mappings()
            .all()
        )
        total = int(rows[0]["total"]) if rows else 0
        return CannibalizedQueryRollup(
            total=total,
            rows=[
                CannibalizedQuery(
                    query=r["query"],
                    clicks=int(r["clicks"]),
                    impressions=int(r["impressions"]),
                    position=float(r["position"]) if r["position"] is not None else None,
                    split=float(r["split"] or 0.0),
                    score=float(r["score"] or 0.0),
                    pages=[
                        _competing(p, int(r["clicks"]), int(r["impressions"])) for p in r["pages"]
                    ],
                )
                for r in rows
            ],
        )

    async def indexable_pages(self, db: AsyncSession, site_id: str) -> list[IndexablePage]:
        rows = await db.execute(
            select(
                SitePage.id,
                SitePage.url,
                SitePage.title,
                SitePage.h1,
                SitePage.canonical,
                SitePage.content_hash,
                SitePage.word_count,
                SitePage.inlinks,
            )
            .where(SitePage.site_id == site_id, CANONICAL_TARGET, SitePage.shallow.is_(False))
            .order_by(SitePage.seq.asc())
        )
        return [IndexablePage.model_validate(dict(r)) for r in rows.mappings()]


cannibalization = CannibalizationRepository()
