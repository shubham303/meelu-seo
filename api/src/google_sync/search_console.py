import re
from typing import Any
from urllib.parse import quote

from src.google_sync.google import GoogleApiError, call

WEBMASTERS = "https://www.googleapis.com/webmasters/v3"
INSPECTION = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
ROW_LIMIT = 25_000
MAX_ROWS_PER_QUERY = 200_000


def _bare(value: str) -> str:
    text = re.sub(r"^sc-domain:", "", str(value))
    text = re.sub(r"^https?://", "", text).rstrip("/")
    return re.sub(r"^www\.", "", text).lower()


def matching_properties(domain: str, properties: list[dict]) -> list[dict]:
    target = _bare(domain)
    return [p for p in properties if _bare(p["siteUrl"]) == target]


async def list_properties(account_id: str) -> list[dict[str, str]]:
    data = await call(account_id, f"{WEBMASTERS}/sites")
    return [
        {"siteUrl": p.get("siteUrl", ""), "permissionLevel": p.get("permissionLevel", "")}
        for p in data.get("siteEntry") or []
        if p.get("permissionLevel") != "siteUnverifiedUser"
    ]


async def query(account_id: str, prop: str, body: dict[str, Any]) -> list[dict[str, Any]]:
    dimensions = body.get("dimensions") or []
    rows: list[dict[str, Any]] = []
    start_row = 0
    while True:
        data = await call(
            account_id,
            f"{WEBMASTERS}/sites/{quote(prop, safe='')}/searchAnalytics/query",
            {
                "type": "web",
                "dataState": "final",
                "aggregationType": "auto",
                **body,
                "dimensions": dimensions,
                "rowLimit": ROW_LIMIT,
                "startRow": start_row,
            },
        )
        batch = data.get("rows") or []
        for r in batch:
            row = {
                "clicks": r.get("clicks") or 0,
                "impressions": r.get("impressions") or 0,
                "position": r.get("position") or 0,
            }
            keys = r.get("keys") or []
            for i, dim in enumerate(dimensions):
                row[dim] = keys[i] if i < len(keys) else ""
            rows.append(row)
        if len(batch) < ROW_LIMIT or start_row + ROW_LIMIT >= MAX_ROWS_PER_QUERY:
            return rows
        start_row += ROW_LIMIT


async def analytics_day(account_id: str, prop: str, day: str) -> list[dict]:
    return await query(
        account_id,
        prop,
        {"startDate": day, "endDate": day, "dimensions": ["query", "page", "device", "country"]},
    )


async def totals_day(account_id: str, prop: str, day: str, data_state: str = "final") -> list[dict]:
    return await query(
        account_id,
        prop,
        {"startDate": day, "endDate": day, "dataState": data_state, "dimensions": ["device"]},
    )


async def pages_day(account_id: str, prop: str, day: str, data_state: str = "final") -> list[dict]:
    return await query(
        account_id,
        prop,
        {"startDate": day, "endDate": day, "dataState": data_state, "dimensions": ["page"]},
    )


async def inspect(account_id: str, prop: str, url: str) -> dict[str, Any]:
    try:
        data = await call(
            account_id,
            INSPECTION,
            {"inspectionUrl": url, "siteUrl": prop, "languageCode": "en-US"},
        )
    except GoogleApiError as e:
        if e.status in (401, 403, 429):
            raise
        return {"url": url, "verdict": None, "coverageState": None, "googleCanonical": None}
    index = (data.get("inspectionResult") or {}).get("indexStatusResult") or {}
    return {
        "url": url,
        "verdict": index.get("verdict"),
        "coverageState": index.get("coverageState"),
        "googleCanonical": index.get("googleCanonical"),
        "lastCrawlTime": index.get("lastCrawlTime"),
    }
