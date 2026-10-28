import asyncio
import re
from typing import Literal

from pydantic import BaseModel

from src.agent.context import current, require_site
from src.agent.server import tool
from src.agent.sql import ensure_workspace_room, quote_ident, user_txn
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data

DOMAIN = "seo-data"


class LlmTarget(BaseModel):
    domain: str | None = None
    keyword: str | None = None


def caller() -> Caller:
    ctx = require_site()
    return Caller(user_id=ctx.user_id, site_id=ctx.site_id)


@tool(provider=DOMAIN)
async def seo_ranked_keywords(
    domain: str,
    limit: int = 100,
    exclude_brand_terms: list[str] | None = None,
    location_code: int | None = None,
    language_code: str | None = None,
) -> dict:
    """Keywords a domain ranks for. exclude_brand_terms drops keywords containing those
    terms (at most eight)."""
    return await seo_data.ranked_keywords(
        caller(), domain, limit, exclude_brand_terms or [], location_code, language_code
    )


@tool(provider=DOMAIN)
async def seo_trend(
    keywords: list[str], location_code: int | None = None, language_code: str | None = None
) -> dict:
    """Daily interest over time for up to 50 keywords. Five keywords per vendor call."""
    return await seo_data.trend(caller(), keywords, location_code, language_code)


@tool(provider=DOMAIN)
async def seo_relevant_pages(
    domain: str,
    limit: int = 100,
    location_code: int | None = None,
    language_code: str | None = None,
) -> dict:
    """A domain's pages ordered by organic traffic, with the keyword count each ranks for."""
    return await seo_data.relevant_pages(caller(), domain, limit, location_code, language_code)


@tool(provider=DOMAIN)
async def seo_lighthouse(url: str, strategy: Literal["mobile", "desktop"] = "mobile") -> dict:
    """Run Lighthouse on one URL for mobile or desktop and return the raw report."""
    return await seo_data.lighthouse(caller(), url, strategy)


@tool(provider=DOMAIN)
async def seo_llm_mentions(
    targets: list[LlmTarget],
    platform: Literal["chat_gpt", "google"] = "google",
    limit: int = 300,
    location_code: int | None = None,
    language_code: str | None = None,
) -> dict:
    """Prompts on an AI platform whose answers mention a domain or keyword (up to ten
    targets), with cited URLs and co-mentioned brands."""
    return await seo_data.llm_mentions(
        caller(),
        [t.model_dump() for t in targets],
        platform,
        limit,
        location_code,
        language_code,
    )


@tool(provider=DOMAIN)
async def maps_rank_at(keyword: str, lat: float, lng: float, skip_cache: bool = False) -> dict:
    """The top 20 Google Maps businesses for a search at one point. A cheap probe, cached 15
    days; skip_cache only when the user asks for fresh results."""
    items = await seo_data.maps_point(caller(), keyword, lat, lng, 15, "en", refresh=skip_cache)
    return {"keyword": keyword, "lat": lat, "lng": lng, "results": items}


@tool(provider=DOMAIN)
async def business_profile(place_id: str, skip_cache: bool = False) -> dict:
    """One business's public Google profile by place id: categories, hours, rating, photos,
    attributes. Cached 15 days."""
    found = await seo_data.business_profile(caller(), place_id, refresh=skip_cache)
    return found or {"place_id": place_id, "found": False}


def write_reviews_table(name: str, rows: list[dict]) -> None:
    ctx = current()
    with user_txn(ctx) as conn:
        ensure_workspace_room(conn, ctx.schema)
        table = quote_ident(name)
        conn.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
        conn.exec_driver_sql(
            f"CREATE TABLE {table} (rating double precision, text text, posted_at text, "
            "reviewer text, owner_replied boolean, owner_reply text)"
        )
        if rows:
            conn.exec_driver_sql(
                f"INSERT INTO {table} VALUES (%s, %s, %s, %s, %s, %s)",
                [
                    (
                        r["rating"],
                        r["text"],
                        r["posted_at"],
                        r["reviewer"],
                        r["owner_replied"],
                        r["owner_reply"],
                    )
                    for r in rows
                ],
            )


@tool(provider=DOMAIN)
async def business_reviews(place_id: str, count: int = 50, skip_cache: bool = False) -> dict:
    """A business's newest Google reviews into a workspace table (rating, text, posted_at,
    reviewer, owner_replied, owner_reply); returns the table name and row count. Takes a few
    minutes, cached 15 days."""
    found = await seo_data.business_reviews(
        caller(), place_id, max(10, min(int(count), 500)), refresh=skip_cache
    )
    name = "business_reviews_" + re.sub(r"[^a-z0-9]", "", place_id.lower())[:32]
    await asyncio.to_thread(write_reviews_table, name, found["reviews"])
    return {
        "table": name,
        "rows": len(found["reviews"]),
        "title": found["title"],
        "rating": found["rating"],
        "reviews_count": found["reviews_count"],
    }
