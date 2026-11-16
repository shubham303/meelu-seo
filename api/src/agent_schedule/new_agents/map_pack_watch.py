from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import (
    NO_WORK,
    CheckContext,
    CheckResult,
    lines,
    refresh_locations,
    rows,
)
from src.agent_schedule.constants import BUSINESS_PROFILE, NO_CREDITS
from src.agent_schedule.definitions import SeedDefinition
from src.providers.errors import NoCreditsError
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.providers.seo_data.shape import own_domain

KEY = "map-pack-watch"
CHECK = "map_pack_watch"
LOCATIONS = 2
SEARCHES = 3
DEPTH = 20
ABOVE_SHOWN = 5
ZOOM = "14z"

PROMPT = """Your job: show how this business could climb in Google Maps for its main local searches.

Below, for each location, are its main local searches, where the business shows in the Google Maps results for each one, and the businesses that show above it, with their reviews, rating, category, photos and website.

Compare only what the list shows. Look for a gap that repeats across the businesses above: far more reviews, a better matching primary category, many more photos, or a website where this business has none. Read local_locations and local_reviews for this business's own profile and reviews. Never invent a number or a fact about another business.

Save at most 3 suggestions with save_local_suggestion, each with a short title of a few words, under 90 characters, the location id, the search as its keyword, the area it is about, what to change in the suggestion, and the competitor facts it rests on in the evidence and facts. Save nothing when this business already leads or the gap is not clear."""


def brand_words(title: str) -> set[str]:
    return {w for w in title.lower().split() if len(w) > 3}


async def searches_for(db: AsyncSession, loc: dict[str, Any]) -> list[str]:
    brand = brand_words(loc["title"] or "")
    found = await rows(
        db,
        """
        select term, sum(coalesce(impressions, 0)) as impressions
        from local_search_terms_monthly
        where location_id = :loc and month >= (now() - interval '6 months')::date
        group by term
        order by impressions desc
        limit 20
        """,
        loc=loc["id"],
    )
    picked: list[str] = []
    for r in found:
        term = (r["term"] or "").strip().lower()
        if term and not brand & set(term.split()) and term not in picked:
            picked.append(term)
        if len(picked) >= SEARCHES:
            break
    category = (loc["primary_category"] or "").strip().lower()
    if category and category not in picked and len(picked) < SEARCHES:
        picked.append(category)
    return picked


def is_this_business(item: dict[str, Any], loc: dict[str, Any], domain: str) -> bool:
    if loc["place_id"] and item.get("place_id") == loc["place_id"]:
        return True
    if domain and own_domain(item.get("domain") or item.get("url")) == domain:
        return True
    return (item.get("title") or "").strip().lower() == (loc["title"] or "").strip().lower()


def business_line(item: dict[str, Any]) -> str:
    rating = item.get("rating") or {}
    website = own_domain(item.get("domain") or item.get("url")) or "no website"
    return (
        f"  - #{item.get('rank_group') or '?'} {item.get('title') or '?'}"
        f" · {rating.get('value') or '?'} stars from {rating.get('votes_count') or 0} reviews"
        f" · category: {item.get('category') or '?'}"
        f" · photos: {item.get('total_photos') if item.get('total_photos') is not None else '?'}"
        f" · {website}"
    )


async def location_block(
    db: AsyncSession, ctx: CheckContext, loc: dict[str, Any], domain: str
) -> list[str]:
    place = {
        "location_coordinate": f"{loc['lat']},{loc['lng']},{ZOOM}",
        "language_code": (loc["language_code"] or "en").lower(),
    }
    caller = Caller(user_id=ctx.user_id, site_id=ctx.site_id)
    out: list[str] = []
    for search in await searches_for(db, loc):
        items = [
            i
            for i in await seo_data.maps_results(caller, search, place, DEPTH)
            if i.get("type") in (None, "maps_search")
        ]
        if not items:
            continue
        mine = next((i for i in items if is_this_business(i, loc, domain)), None)
        rank = mine.get("rank_group") if mine else None
        above = [
            i
            for i in items
            if i is not mine and (rank is None or (i.get("rank_group") or 0) < rank)
        ]
        where = f"shows at #{rank}" if rank else f"is not in the top {DEPTH}"
        out.append(f'- "{search}": this business {where}')
        if mine:
            out.append("  this business:")
            out.append(business_line(mine))
        if above:
            out.append("  above it:")
            out.extend(business_line(i) for i in above[:ABOVE_SHOWN])
    return out


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    await refresh_locations(db, ctx)
    locations = await rows(
        db,
        """
        select id, title, primary_category, place_id, lat, lng, language_code,
               average_rating, review_count, website_uri
        from local_locations where site_id = :site order by seq
        """,
        site=ctx.site_id,
    )
    if not locations:
        return CheckResult(work=False, reason=f"needs_{BUSINESS_PROFILE}")
    domain = own_domain(ctx.domain)
    blocks: list[str] = []
    try:
        for loc in [loc for loc in locations if loc["lat"] is not None and loc["lng"] is not None][
            :LOCATIONS
        ]:
            found = await location_block(db, ctx, loc, domain)
            if found:
                blocks.append(
                    lines(
                        f"Location id {loc['id']} · {loc['title']} · {loc['average_rating'] or '?'}"
                        f" stars from {loc['review_count'] or 0} reviews"
                        f" · category: {loc['primary_category'] or '(none)'}:",
                        found,
                    )
                )
    except NoCreditsError:
        return CheckResult(work=False, reason=NO_CREDITS)
    if not blocks:
        return NO_WORK
    return CheckResult(work=True, context="\n\n".join(blocks))


SEED = SeedDefinition(
    key=KEY,
    desk="local-seo",
    desks=["local-seo"],
    name="Map pack watch",
    job="Where you show in Google Maps for your main local searches, and what the businesses above you have",
    action="ask-local-seo",
    check=CHECK,
    every_days=14,
    prompt=PROMPT,
    writes=["save_local_suggestion"],
    needs=[BUSINESS_PROFILE],
)
