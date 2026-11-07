from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, update

from tests.conftest import signup

DOMAIN = "sync.example.com"
PROXY_CALLS: list[dict] = []


def _search_rows(body: dict) -> dict:
    dims = body.get("dimensions") or []
    if body.get("startRow"):
        return {"rows": []}
    values = {
        "query": "tomato seeds",
        "page": f"https://{DOMAIN}/seeds",
        "device": "DESKTOP",
        "country": "usa",
    }
    return {
        "rows": [
            {"keys": [values[d] for d in dims], "clicks": 2, "impressions": 40, "position": 4.5}
        ]
    }


def _report(body: dict) -> dict:
    dims = [d["name"] for d in body["dimensions"]]
    metrics = [m["name"] for m in body["metrics"]]
    if body.get("offset"):
        return {"rows": []}
    day = body["dateRanges"][0]["startDate"].replace("-", "")
    sample = {
        "date": day,
        "sessionDefaultChannelGroup": "Organic Search",
        "sessionSource": "google",
        "sessionMedium": "organic",
        "landingPage": "/seeds",
        "pagePath": "/seeds",
        "eventName": "page_view",
        "country": "United States",
        "deviceCategory": "desktop",
        "operatingSystem": "macOS",
        "browser": "Chrome",
    }
    return {
        "dimensionHeaders": [{"name": d} for d in dims],
        "metricHeaders": [{"name": m} for m in metrics],
        "rows": [
            {
                "dimensionValues": [{"value": sample[d]} for d in dims],
                "metricValues": [{"value": "3"} for _ in metrics],
            }
        ],
    }


async def fake_proxy(account_id, method, endpoint, *, body=None, query=None):
    PROXY_CALLS.append({"account": account_id, "endpoint": endpoint, "body": body})
    if endpoint.endswith("/webmasters/v3/sites"):
        data = {"siteEntry": [{"siteUrl": f"sc-domain:{DOMAIN}", "permissionLevel": "siteOwner"}]}
    elif "searchAnalytics/query" in endpoint:
        data = _search_rows(body)
    elif "urlInspection" in endpoint:
        data = {
            "inspectionResult": {
                "indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}
            }
        }
    elif endpoint.endswith("/accountSummaries"):
        data = {
            "accountSummaries": [
                {
                    "account": "accounts/1",
                    "displayName": "Acme",
                    "propertySummaries": [
                        {"property": "properties/123", "displayName": "Acme web"}
                    ],
                }
            ]
        }
    elif endpoint.endswith(":runReport"):
        data = _report(body)
    else:
        return {"status": 404, "data": {"error": {"message": f"unexpected {endpoint}"}}}
    return {"status": 200, "data": data}


async def fake_accounts(ids):
    return [{"id": i, "status": "ACTIVE", "alias": "owner@example.com"} for i in ids]


@pytest.fixture(autouse=True)
def fake_composio(monkeypatch):
    from src.connected_apps import composio

    PROXY_CALLS.clear()
    monkeypatch.setattr(composio, "proxy", fake_proxy)
    monkeypatch.setattr(composio, "connected_accounts", fake_accounts)


@pytest.fixture
async def site(client, email):
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": DOMAIN, "name": "Sync"}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def connect(site_id: str, toolkit: str, status: str = "ACTIVE") -> None:
    from src.connected_apps.repository import connected_apps
    from src.core.database import unit_of_work
    from src.sites.models.site import Site

    async with unit_of_work() as db:
        owner = (await db.execute(select(Site.user_id).where(Site.id == site_id))).scalar_one()
        await connected_apps.create(
            db, owner, site_id, "sources", toolkit, f"ca_{toolkit}_{site_id}", status
        )


async def run_search():
    from src.google_sync.worker import claim_search, run_next

    return await run_next(claim_search)


async def run_traffic():
    from src.google_sync.worker import claim_traffic, run_next

    return await run_next(claim_traffic)


async def start(site_id: str, kind: str):
    from src.core.database import unit_of_work
    from src.seo.site_search.service import site_search_service
    from src.seo.site_traffic.service import site_traffic_service
    from src.sites.models.site import Site

    async with unit_of_work() as db:
        owner = (await db.execute(select(Site.user_id).where(Site.id == site_id))).scalar_one()
        service = site_search_service if kind == "search" else site_traffic_service
        started = await service.start_sync(db, owner, site_id, "user")
    assert started.started
    return started.sync


async def count(model, site_id: str) -> int:
    from src.core.database import unit_of_work

    async with unit_of_work() as db:
        return (
            await db.execute(
                select(func.count()).select_from(model).where(model.site_id == site_id)
            )
        ).scalar_one()


async def drain(runner) -> None:
    while await runner():
        pass


async def test_search_console_backfills_16_months_then_only_new_days(site):
    from src.core.database import unit_of_work
    from src.seo.site_search.models.site_search_daily import SiteSearchDaily
    from src.seo.site_search.repositories.site_search_sync import site_search_syncs
    from src.sites.models.site import Site

    await connect(site["id"], "google_search_console")
    sync = await start(site["id"], "search")
    await drain(run_search)

    async with unit_of_work() as db:
        done = await site_search_syncs.get(db, site["id"], sync.id)
        prop = (
            await db.execute(select(Site.gsc_property).where(Site.id == site["id"]))
        ).scalar_one()
    assert done.status == "completed", done.error
    assert prop == f"sc-domain:{DOMAIN}"
    assert done.days_done > 470
    first_rows = await count(SiteSearchDaily, site["id"])
    assert first_rows == done.days_done
    assert all(c["account"] == f"ca_google_search_console_{site['id']}" for c in PROXY_CALLS)

    PROXY_CALLS.clear()
    again = await start(site["id"], "search")
    await drain(run_search)
    async with unit_of_work() as db:
        second = await site_search_syncs.get(db, site["id"], again.id)
    assert second.status == "completed", second.error
    assert second.days_done <= 3
    assert await count(SiteSearchDaily, site["id"]) >= first_rows


async def test_search_console_stops_when_the_property_is_ambiguous(site, monkeypatch):
    from src.connected_apps import composio
    from src.core.database import unit_of_work
    from src.seo.site_search.repositories.site_search_sync import site_search_syncs

    async def two_properties(account_id, method, endpoint, *, body=None, query=None):
        return {
            "status": 200,
            "data": {
                "siteEntry": [
                    {"siteUrl": f"sc-domain:{DOMAIN}", "permissionLevel": "siteOwner"},
                    {"siteUrl": f"https://{DOMAIN}/", "permissionLevel": "siteOwner"},
                ]
            },
        }

    monkeypatch.setattr(composio, "proxy", two_properties)
    await connect(site["id"], "google_search_console")
    sync = await start(site["id"], "search")
    await drain(run_search)
    async with unit_of_work() as db:
        done = await site_search_syncs.get(db, site["id"], sync.id)
    assert done.status == "failed"
    assert "more than one property" in done.error


async def test_analytics_needs_a_property_then_stores_every_report(site, client):
    from src.core.database import unit_of_work
    from src.seo.site_traffic.models.site_traffic_landing_daily import SiteTrafficLandingDaily
    from src.seo.site_traffic.models.site_traffic_totals_daily import SiteTrafficTotalsDaily
    from src.seo.site_traffic.repositories.site_traffic_sync import site_traffic_syncs

    await connect(site["id"], "google_analytics")
    sync = await start(site["id"], "traffic")
    await drain(run_traffic)
    async with unit_of_work() as db:
        failed = await site_traffic_syncs.get(db, site["id"], sync.id)
    assert failed.status == "failed"
    assert "No Google Analytics property" in failed.error

    headers = {"x-meelu-site": site["id"]}
    r = await client.get("/api/v1/site/google/analytics/properties", headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["data"]["accounts"][0]["properties"][0]["property"] == "properties/123"
    r = await client.put(
        "/api/v1/site/traffic/property", headers=headers, json={"property": "properties/123"}
    )
    assert r.status_code == 200, r.text

    sync = await start(site["id"], "traffic")
    await drain(run_traffic)
    async with unit_of_work() as db:
        done = await site_traffic_syncs.get(db, site["id"], sync.id)
    assert done.status == "completed", done.error
    assert done.days_done > 470
    assert await count(SiteTrafficTotalsDaily, site["id"]) > 10
    assert await count(SiteTrafficLandingDaily, site["id"]) > 10


async def test_the_schedule_opens_one_sync_a_day_for_connected_sites(site):
    from src.core.database import unit_of_work
    from src.google_sync.settings import google_sync_settings
    from src.google_sync.worker import schedule_once
    from src.seo.site_search.models.site_search_sync import SiteSearchSync
    from src.seo.site_search.repositories.site_search_sync import site_search_syncs
    from src.seo.site_traffic.repositories.site_traffic_sync import site_traffic_syncs

    settings = google_sync_settings()
    await schedule_once(settings)
    async with unit_of_work() as db:
        assert await site_search_syncs.active(db, site["id"]) is None

    await connect(site["id"], "google_search_console")
    await connect(site["id"], "google_analytics")
    await schedule_once(settings)
    async with unit_of_work() as db:
        queued = await site_search_syncs.active(db, site["id"])
        assert await site_traffic_syncs.active(db, site["id"]) is None
    assert queued is not None and queued.trigger == "schedule"

    await drain(run_search)
    await schedule_once(settings)
    async with unit_of_work() as db:
        assert await site_search_syncs.active(db, site["id"]) is None
        await db.execute(
            update(SiteSearchSync)
            .where(SiteSearchSync.site_id == site["id"])
            .values(created_at=datetime.now(UTC) - timedelta(hours=25))
        )
    await schedule_once(settings)
    async with unit_of_work() as db:
        assert await site_search_syncs.active(db, site["id"]) is not None


async def test_google_status_and_search_console_properties(site, client):
    headers = {"x-meelu-site": site["id"]}
    r = await client.get("/api/v1/site/google", headers=headers)
    assert r.status_code == 200, r.text
    assert [s["connected"] for s in r.json()["data"]["sources"]] == [False, False]

    r = await client.get("/api/v1/site/google/search-console/properties", headers=headers)
    assert r.status_code == 409

    await connect(site["id"], "google_search_console")
    r = await client.get("/api/v1/site/google", headers=headers)
    sources = {s["source"]: s for s in r.json()["data"]["sources"]}
    assert sources["search-console"]["connected"] is True
    assert sources["search-console"]["label"] == "owner@example.com"
    assert sources["analytics"]["connected"] is False

    r = await client.get("/api/v1/site/google/search-console/properties", headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["data"]["matching"] == [
        {"siteUrl": f"sc-domain:{DOMAIN}", "permissionLevel": "siteOwner"}
    ]

    r = await client.get("/api/v1/site/google/youtube/properties", headers=headers)
    assert r.status_code == 404


async def test_one_url_can_be_inspected_again(site, client):
    from src.core.database import unit_of_work
    from src.sites.models.site import Site

    headers = {"x-meelu-site": site["id"]}
    await connect(site["id"], "google_search_console")
    r = await client.post(
        "/api/v1/site/google/search-console/inspect",
        headers=headers,
        json={"url": f"https://{DOMAIN}/"},
    )
    assert r.status_code == 409
    async with unit_of_work() as db:
        await db.execute(
            update(Site).where(Site.id == site["id"]).values(gsc_property=f"sc-domain:{DOMAIN}")
        )
    r = await client.post(
        "/api/v1/site/google/search-console/inspect",
        headers=headers,
        json={"url": f"https://{DOMAIN}/"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["inspection"]["verdict"] == "PASS"


async def test_a_new_connection_starts_its_first_sync_without_the_dashboard(site):
    from src.core.database import unit_of_work
    from src.google_sync.first_sync import start_all_first_syncs
    from src.seo.site_search.repositories.site_search_sync import site_search_syncs
    from src.seo.site_traffic.repositories.site_traffic_sync import site_traffic_syncs
    from src.sites.models.site import Site

    await connect(site["id"], "google_search_console", "INITIATED")
    await connect(site["id"], "google_analytics", "INITIATED")
    async with unit_of_work() as db:
        await start_all_first_syncs(db)
    async with unit_of_work() as db:
        first = await site_search_syncs.active(db, site["id"])
        assert await site_traffic_syncs.active(db, site["id"]) is None
    assert first is not None and first.trigger == "connect"

    await drain(run_search)
    async with unit_of_work() as db:
        await start_all_first_syncs(db)
        assert await site_search_syncs.active(db, site["id"]) is None
        await db.execute(
            update(Site).where(Site.id == site["id"]).values(ga_property="properties/123")
        )
    async with unit_of_work() as db:
        await start_all_first_syncs(db)
    async with unit_of_work() as db:
        traffic = await site_traffic_syncs.active(db, site["id"])
    assert traffic is not None and traffic.trigger == "connect"


async def test_opening_the_status_starts_the_first_sync_at_once(site, client):
    from src.core.database import unit_of_work
    from src.seo.site_search.repositories.site_search_sync import site_search_syncs

    await connect(site["id"], "google_search_console")
    r = await client.get("/api/v1/site/google", headers={"x-meelu-site": site["id"]})
    assert r.status_code == 200, r.text
    async with unit_of_work() as db:
        queued = await site_search_syncs.active(db, site["id"])
    assert queued is not None and queued.trigger == "connect"
