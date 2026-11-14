from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.connected_apps.catalog import (
    BUSINESS_PROFILE,
    GBP_ACCOUNTS,
    GBP_CATEGORIES,
    GBP_CREATE_POST,
    GBP_DAILY_METRICS,
    GBP_DELETE_POST,
    GBP_DELETE_REPLY,
    GBP_LOCATION,
    GBP_LOCATIONS,
    GBP_REPLY,
    GBP_REVIEWS,
    GBP_SEARCH_KEYWORDS,
    GBP_UPDATE_LOCATION,
    LOCAL_SEO,
)
from src.connected_apps.schemas import ConnectedAppRecord
from src.connected_apps.service import connected_app_service
from src.local_seo.shape import (
    cursor,
    day,
    decimal,
    dicts,
    items,
    number,
    pick,
    stars,
    timestamp,
)

READ_MASK = ",".join(
    (
        "name",
        "languageCode",
        "title",
        "phoneNumbers",
        "categories",
        "storefrontAddress",
        "websiteUri",
        "regularHours",
        "specialHours",
        "serviceArea",
        "latlng",
        "openInfo",
        "metadata",
        "profile",
        "serviceItems",
    )
)
LIST_MASK = "name,title,storefrontAddress,websiteUri"
METRICS = {
    "BUSINESS_IMPRESSIONS_DESKTOP_MAPS": "impressions_desktop_maps",
    "BUSINESS_IMPRESSIONS_DESKTOP_SEARCH": "impressions_desktop_search",
    "BUSINESS_IMPRESSIONS_MOBILE_MAPS": "impressions_mobile_maps",
    "BUSINESS_IMPRESSIONS_MOBILE_SEARCH": "impressions_mobile_search",
    "CALL_CLICKS": "calls",
    "BUSINESS_DIRECTION_REQUESTS": "directions",
    "WEBSITE_CLICKS": "website_clicks",
    "BUSINESS_CONVERSATIONS": "conversations",
    "BUSINESS_BOOKINGS": "bookings",
}
REVIEW_PAGE = 20
MAX_ACCOUNTS = 20


async def account(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None
) -> ConnectedAppRecord:
    return await connected_app_service.account(
        db, user_id, site_id, LOCAL_SEO.name, BUSINESS_PROFILE, connection_id
    )


async def _read(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    action: str,
    arguments: dict[str, Any],
    connection_id: str | None,
) -> Any:
    result = await connected_app_service.run(
        db, user_id, site_id, LOCAL_SEO.name, "read", action, arguments, connection_id
    )
    return result.data


async def _write(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    action: str,
    arguments: dict[str, Any],
    connection_id: str | None,
) -> Any:
    result = await connected_app_service.run(
        db, user_id, site_id, LOCAL_SEO.name, "write", action, arguments, connection_id
    )
    return result.data


def v4_location(account_name: str, location_name: str) -> str:
    return f"{account_name}/{location_name}"


async def accounts(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None
) -> list[str]:
    data = await _read(
        db, user_id, site_id, GBP_ACCOUNTS, {"page_size": MAX_ACCOUNTS}, connection_id
    )
    names = [
        d["name"] for d in dicts(data, lambda d: str(d.get("name", "")).startswith("accounts/"))
    ]
    return list(dict.fromkeys(names))


async def locations(
    db: AsyncSession, user_id: str, site_id: str, account_name: str, connection_id: str | None
) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    page: str | None = None
    while True:
        arguments: dict[str, Any] = {"account_name": account_name, "read_mask": LIST_MASK}
        if page:
            arguments["cursor"] = page
        data = await _read(db, user_id, site_id, GBP_LOCATIONS, arguments, connection_id)
        found += [
            d
            for d in dicts(data, lambda d: str(d.get("name", "")).startswith("locations/"))
            if d.get("title")
        ]
        page = cursor(data)
        if not page:
            return found


async def location(
    db: AsyncSession, user_id: str, site_id: str, location_name: str, connection_id: str | None
) -> dict[str, Any]:
    data = await _read(
        db,
        user_id,
        site_id,
        GBP_LOCATION,
        {"location_name": location_name, "read_mask": READ_MASK},
        connection_id,
    )
    matches = dicts(data, lambda d: d.get("name") == location_name)
    if matches:
        return matches[0]
    titled = dicts(data, lambda d: "title" in d)
    if titled:
        return titled[0]
    raise ValueError("Google returned the location without its profile.")


async def update_location(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    location_name: str,
    patch: dict[str, Any],
    mask: list[str],
    connection_id: str | None,
) -> None:
    await _write(
        db,
        user_id,
        site_id,
        GBP_UPDATE_LOCATION,
        {"location_name": location_name, "location": patch, "update_mask": ",".join(mask)},
        connection_id,
    )


async def reviews_page(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    v4_name: str,
    page: str | None,
    connection_id: str | None,
) -> tuple[list[dict[str, Any]], float | None, int | None, str | None]:
    arguments: dict[str, Any] = {
        "location_name": v4_name,
        "order_by": "updateTime desc",
        "page_size": REVIEW_PAGE,
    }
    if page:
        arguments["cursor"] = page
    data = await _read(db, user_id, site_id, GBP_REVIEWS, arguments, connection_id)
    rows = [review(r) for r in items(data, "reviews")]
    average = next(
        (
            decimal(pick(d, "averageRating"))
            for d in dicts(data, lambda d: pick(d, "averageRating") is not None)
        ),
        None,
    )
    total = next(
        (
            number(pick(d, "totalReviewCount"))
            for d in dicts(data, lambda d: pick(d, "totalReviewCount") is not None)
        ),
        None,
    )
    return [r for r in rows if r["review_name"]], average, total, cursor(data)


def review(raw: dict[str, Any]) -> dict[str, Any]:
    reply = pick(raw, "reviewReply") or {}
    reviewer = pick(raw, "reviewer") or {}
    return {
        "review_name": pick(raw, "name"),
        "rating": stars(pick(raw, "starRating")),
        "text": pick(raw, "comment"),
        "reviewer": pick(reviewer, "displayName"),
        "posted_at": timestamp(pick(raw, "createTime")),
        "edited_at": timestamp(pick(raw, "updateTime")),
        "reply": pick(reply, "comment"),
        "replied_at": timestamp(pick(reply, "updateTime")),
    }


async def reply(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    review_name: str,
    text: str,
    connection_id: str | None,
) -> None:
    await _write(
        db,
        user_id,
        site_id,
        GBP_REPLY,
        {"review_name": review_name, "comment": text},
        connection_id,
    )


async def delete_reply(
    db: AsyncSession, user_id: str, site_id: str, review_name: str, connection_id: str | None
) -> None:
    await _write(
        db, user_id, site_id, GBP_DELETE_REPLY, {"review_name": review_name}, connection_id
    )


async def daily_metrics(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    location_name: str,
    start: date,
    end: date,
    connection_id: str | None,
) -> dict[date, dict[str, int | None]]:
    data = await _read(
        db,
        user_id,
        site_id,
        GBP_DAILY_METRICS,
        {
            "location_name": location_name,
            "daily_metrics": list(METRICS),
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        connection_id,
    )
    days: dict[date, dict[str, int | None]] = {}
    for series in dicts(data, lambda d: (pick(d, "dailyMetric") or pick(d, "metric")) in METRICS):
        column = METRICS[pick(series, "dailyMetric") or pick(series, "metric")]
        points = dicts(series, lambda d: pick(d, "date") is not None)
        if pick(series, "date") is not None:
            points = [series]
        for point in points:
            when = day(pick(point, "date"))
            if when is None:
                continue
            days.setdefault(when, {})[column] = number(pick(point, "value")) or 0
    return days


async def search_keywords(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    location_name: str,
    month: date,
    connection_id: str | None,
) -> list[dict[str, Any]]:
    label = month.strftime("%Y-%m")
    terms: list[dict[str, Any]] = []
    page: str | None = None
    while True:
        arguments: dict[str, Any] = {
            "location_name": location_name,
            "start_month": label,
            "end_month": label,
        }
        if page:
            arguments["cursor"] = page
        data = await _read(db, user_id, site_id, GBP_SEARCH_KEYWORDS, arguments, connection_id)
        for row in dicts(data, lambda d: pick(d, "searchKeyword") is not None):
            insight = pick(row, "insightsValue") or {}
            terms.append(
                {
                    "term": str(pick(row, "searchKeyword")).strip(),
                    "impressions": number(pick(insight, "value")),
                    "below_threshold": number(pick(insight, "threshold")),
                }
            )
        page = cursor(data)
        if not page:
            return [t for t in terms if t["term"]]


async def categories(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    query: str,
    region_code: str,
    language_code: str,
    connection_id: str | None,
) -> list[dict[str, str]]:
    data = await _read(
        db,
        user_id,
        site_id,
        GBP_CATEGORIES,
        {
            "filter": f"displayName={query}",
            "region_code": region_code,
            "language_code": language_code,
            "page_size": 25,
        },
        connection_id,
    )
    return [
        {"name": d["name"], "display_name": str(pick(d, "displayName") or d["name"])}
        for d in dicts(data, lambda d: str(d.get("name", "")).startswith("categories/"))
    ]


async def create_post(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    v4_name: str,
    language_code: str,
    summary: str,
    action_type: str | None,
    action_url: str | None,
    connection_id: str | None,
) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "location_name": v4_name,
        "language_code": language_code,
        "topic_type": "STANDARD",
        "summary": summary,
    }
    if action_type:
        arguments["call_to_action"] = {
            "action_type": action_type,
            **({"url": action_url} if action_url else {}),
        }
    data = await _write(db, user_id, site_id, GBP_CREATE_POST, arguments, connection_id)
    posted = dicts(data, lambda d: "/localPosts/" in str(d.get("name", "")))
    raw = posted[0] if posted else {}
    return {
        "post_name": raw.get("name"),
        "state": pick(raw, "state"),
        "search_url": pick(raw, "searchUrl"),
    }


async def delete_post(
    db: AsyncSession, user_id: str, site_id: str, post_name: str, connection_id: str | None
) -> None:
    await _write(db, user_id, site_id, GBP_DELETE_POST, {"post_name": post_name}, connection_id)


def address_text(address: dict[str, Any]) -> str | None:
    lines = [str(line) for line in pick(address, "addressLines") or [] if line]
    parts = [
        *lines,
        pick(address, "sublocality"),
        pick(address, "locality"),
        pick(address, "administrativeArea"),
        pick(address, "postalCode"),
        pick(address, "regionCode"),
    ]
    text = ", ".join(str(p) for p in parts if p)
    return text or None


def columns(raw: dict[str, Any]) -> dict[str, Any]:
    cats = pick(raw, "categories") or {}
    primary = pick(cats, "primaryCategory") or {}
    phones = pick(raw, "phoneNumbers") or {}
    address = pick(raw, "storefrontAddress") or {}
    latlng = pick(raw, "latlng") or {}
    meta = pick(raw, "metadata") or {}
    return {
        "title": str(pick(raw, "title") or "").strip() or "Untitled location",
        "primary_category": pick(primary, "displayName"),
        "primary_category_id": pick(primary, "name"),
        "additional_categories": [
            {"name": pick(c, "name"), "display_name": pick(c, "displayName")}
            for c in pick(cats, "additionalCategories") or []
            if isinstance(c, dict)
        ],
        "phone": pick(phones, "primaryPhone"),
        "additional_phones": [str(p) for p in pick(phones, "additionalPhones") or []],
        "website_uri": pick(raw, "websiteUri"),
        "address": address,
        "address_text": address_text(address),
        "region_code": pick(address, "regionCode"),
        "language_code": pick(raw, "languageCode") or pick(address, "languageCode"),
        "lat": decimal(pick(latlng, "latitude")),
        "lng": decimal(pick(latlng, "longitude")),
        "service_area": pick(raw, "serviceArea") or {},
        "regular_hours": pick(raw, "regularHours") or {},
        "special_hours": pick(raw, "specialHours") or {},
        "description": pick(pick(raw, "profile") or {}, "description"),
        "services": [s for s in pick(raw, "serviceItems") or [] if isinstance(s, dict)],
        "open_status": pick(pick(raw, "openInfo") or {}, "status"),
        "place_id": pick(meta, "placeId"),
        "maps_uri": pick(meta, "mapsUri"),
        "new_review_uri": pick(meta, "newReviewUri"),
        "profile": raw,
    }
