from typing import Any
from urllib.parse import quote

from src.google_sync.google import call

ADMIN = "https://analyticsadmin.googleapis.com/v1alpha"
DATA = "https://analyticsdata.googleapis.com/v1beta"
ROW_LIMIT = 10_000

REPORTS: tuple[tuple[str, tuple[str, ...], tuple[str, ...], dict[str, str]], ...] = (
    (
        "totals",
        ("date",),
        (
            "totalUsers",
            "newUsers",
            "sessions",
            "engagedSessions",
            "screenPageViews",
            "userEngagementDuration",
            "keyEvents",
            "totalRevenue",
        ),
        {
            "users": "totalUsers",
            "newUsers": "newUsers",
            "sessions": "sessions",
            "engagedSessions": "engagedSessions",
            "pageViews": "screenPageViews",
            "engagementSeconds": "userEngagementDuration",
            "keyEvents": "keyEvents",
            "revenue": "totalRevenue",
        },
    ),
    (
        "channels",
        ("date", "sessionDefaultChannelGroup", "sessionSource", "sessionMedium"),
        ("sessions", "totalUsers", "newUsers", "engagedSessions", "keyEvents", "totalRevenue"),
        {
            "channel": "sessionDefaultChannelGroup",
            "source": "sessionSource",
            "medium": "sessionMedium",
            "sessions": "sessions",
            "users": "totalUsers",
            "newUsers": "newUsers",
            "engagedSessions": "engagedSessions",
            "keyEvents": "keyEvents",
            "revenue": "totalRevenue",
        },
    ),
    (
        "landing",
        ("date", "landingPage", "sessionDefaultChannelGroup"),
        ("sessions", "engagedSessions", "keyEvents", "totalRevenue"),
        {
            "landingPage": "landingPage",
            "channel": "sessionDefaultChannelGroup",
            "sessions": "sessions",
            "engagedSessions": "engagedSessions",
            "keyEvents": "keyEvents",
            "revenue": "totalRevenue",
        },
    ),
    (
        "pages",
        ("date", "pagePath"),
        ("screenPageViews", "activeUsers", "userEngagementDuration", "keyEvents"),
        {
            "pagePath": "pagePath",
            "views": "screenPageViews",
            "users": "activeUsers",
            "engagementSeconds": "userEngagementDuration",
            "keyEvents": "keyEvents",
        },
    ),
    (
        "events",
        ("date", "eventName"),
        ("eventCount", "totalUsers", "keyEvents"),
        {
            "eventName": "eventName",
            "eventCount": "eventCount",
            "users": "totalUsers",
            "keyEvents": "keyEvents",
        },
    ),
    (
        "geo",
        ("date", "country"),
        ("sessions", "totalUsers", "newUsers", "keyEvents", "totalRevenue"),
        {
            "country": "country",
            "sessions": "sessions",
            "users": "totalUsers",
            "newUsers": "newUsers",
            "keyEvents": "keyEvents",
            "revenue": "totalRevenue",
        },
    ),
    (
        "tech",
        ("date", "deviceCategory", "operatingSystem", "browser"),
        ("sessions", "totalUsers"),
        {
            "deviceCategory": "deviceCategory",
            "os": "operatingSystem",
            "browser": "browser",
            "sessions": "sessions",
            "users": "totalUsers",
        },
    ),
)


def property_id(prop: str) -> str:
    return str(prop or "").removeprefix("properties/")


def iso_day(compact: str) -> str:
    raw = str(compact or "")
    return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}" if len(raw) == 8 and raw.isdigit() else raw


async def list_properties(account_id: str) -> list[dict[str, Any]]:
    accounts: list[dict[str, Any]] = []
    page_token = ""
    while True:
        query = {"pageSize": "200", **({"pageToken": page_token} if page_token else {})}
        data = await call(account_id, f"{ADMIN}/accountSummaries", query=query)
        for summary in data.get("accountSummaries") or []:
            accounts.append(
                {
                    "account": summary.get("account") or summary.get("name") or "",
                    "name": summary.get("displayName") or "",
                    "properties": [
                        {
                            "property": p.get("property") or "",
                            "propertyId": property_id(p.get("property") or ""),
                            "name": p.get("displayName") or "",
                            "kind": p.get("propertyType"),
                        }
                        for p in summary.get("propertySummaries") or []
                    ],
                }
            )
        page_token = data.get("nextPageToken") or ""
        if not page_token:
            return accounts


def _zip(headers: list[dict], values: list[dict], as_number: bool) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for i, header in enumerate(headers or []):
        value = (values[i] if i < len(values or []) else {}).get("value")
        if as_number:
            try:
                row[header["name"]] = float(value or 0)
            except (TypeError, ValueError):
                row[header["name"]] = 0.0
        else:
            row[header["name"]] = value or ""
    return row


async def run_report(
    account_id: str, prop: str, start: str, end: str, dimensions: tuple, metrics: tuple
) -> list[dict[str, Any]]:
    pid = property_id(prop)
    if not pid:
        raise ValueError("A report needs the Analytics property it reads.")
    rows: list[dict[str, Any]] = []
    offset = 0
    while True:
        data = await call(
            account_id,
            f"{DATA}/properties/{quote(pid, safe='')}:runReport",
            {
                "dateRanges": [{"startDate": start, "endDate": end}],
                "dimensions": [{"name": d} for d in dimensions],
                "metrics": [{"name": m} for m in metrics],
                "limit": ROW_LIMIT,
                "offset": offset,
                "keepEmptyRows": False,
            },
        )
        batch = data.get("rows") or []
        for r in batch:
            rows.append(
                {
                    **_zip(data.get("dimensionHeaders"), r.get("dimensionValues"), False),
                    **_zip(data.get("metricHeaders"), r.get("metricValues"), True),
                }
            )
        if len(batch) < ROW_LIMIT:
            return rows
        offset += ROW_LIMIT


def shaped(raw: dict[str, Any], columns: dict[str, str]) -> dict[str, Any]:
    return {"day": iso_day(raw.get("date", "")), **{k: raw.get(v, "") for k, v in columns.items()}}
