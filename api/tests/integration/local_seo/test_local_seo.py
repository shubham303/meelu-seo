import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import signup

DOMAIN = "brightpipe.example.com"
PLACE = "place-own"


def location(**overrides):
    base = {
        "gbpName": "locations/1",
        "title": "Bright Pipe Leeds",
        "placeId": PLACE,
        "primaryCategory": "Plumber",
        "additionalCategories": ["Drainage service"],
        "address": "14 Kirkstall Rd, Leeds",
        "lat": 53.8,
        "lng": -1.55,
        "phone": "0113 496 0000",
        "websiteUri": f"https://{DOMAIN}/",
        "description": "Family-run plumbers.",
        "hours": [{"day": "MONDAY", "open": "08:00", "close": "18:00"}],
        "services": [],
        "profileState": {"verified": True},
    }
    return {**base, **overrides}


@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    from src.settings import settings

    monkeypatch.setattr(settings, "local_seo_enabled", True)


@pytest.fixture
async def site(client, email):
    await signup(client, email, credits=10.0)
    r = await client.post("/api/v1/sites", json={"domain": DOMAIN, "name": "Bright Pipe"})
    assert r.status_code in (200, 201), r.text
    client.headers["x-meelu-site"] = r.json()["data"]["id"]
    return r.json()["data"]


@pytest.fixture
def maps(monkeypatch):
    from src.providers.seo_data.service import seo_data

    calls = []

    async def maps_grid(caller, keyword, points, zoom, language, refresh=False):
        calls.append({"keyword": keyword, "points": len(points), "refresh": refresh})
        out = []
        for i, _ in enumerate(points):
            rivals = [
                {
                    "rank": 1,
                    "title": "FlowFix",
                    "place_id": "place-flowfix",
                    "cid": None,
                    "category": "Emergency plumber",
                    "rating": 4.9,
                    "votes": 610,
                    "domain": "flowfix.example",
                },
            ]
            if i % 2 == 0:
                rivals.append(
                    {
                        "rank": 2,
                        "title": "Bright Pipe Leeds",
                        "place_id": PLACE,
                        "cid": None,
                        "category": "Plumber",
                        "rating": 4.6,
                        "votes": 212,
                        "domain": DOMAIN,
                    }
                )
            out.append(rivals)
        if caller.spend is not None:
            caller.spend.micros += 29400
        return out, False

    monkeypatch.setattr(seo_data, "maps_grid", maps_grid)
    return calls


@pytest.fixture
def labels(monkeypatch):
    from src.providers.json_data_extractor.adapter import EXTRACT, JsonDataExtractorAdapter
    from src.providers.json_data_extractor.service import json_data_extractor
    from src.providers.registry import VendorResponse

    class FakeLabels(JsonDataExtractorAdapter):
        id = "fake-labels"
        name = "Fake labels"
        capabilities = frozenset({EXTRACT})
        charges = False

        async def extract(self, instructions, data, schema):
            return VendorResponse(
                {
                    "model": "fake",
                    "result": {
                        "reviews": [
                            {
                                "id": r["id"],
                                "sentiment": "negative" if (r["rating"] or 5) <= 2 else "positive",
                                "topics": ["Price"] if "quote" in (r["text"] or "") else ["speed"],
                            }
                            for r in data["reviews"]
                        ]
                    },
                },
                0,
            )

    monkeypatch.setattr(json_data_extractor, "adapters", [FakeLabels()])


async def sync(client, *locations):
    r = await client.post("/api/v1/local/sync/locations", json={"locations": list(locations)})
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def wait_scan(client, scan_id):
    for _ in range(100):
        r = await client.get(f"/api/v1/local/scans/{scan_id}")
        body = r.json()["data"]
        if body["status"] not in ("queued", "running"):
            return body
        await asyncio.sleep(0.05)
    raise AssertionError("scan did not finish")


async def test_sync_creates_locations_and_profile_issues(client, site):
    synced = await sync(client, location())
    loc = synced["locations"][0]
    assert loc["title"] == "Bright Pipe Leeds"
    assert synced["changes"] == 0

    r = await client.get(f"/api/v1/local/locations/{loc['id']}/issues")
    kinds = {i["kind"] for i in r.json()["data"]}
    assert "services_missing" in kinds
    assert "special_hours_missing" in kinds
    assert "website_missing" not in kinds and "phone_missing" not in kinds

    synced = await sync(
        client,
        location(
            hours=[{"day": "MONDAY", "open": "09:00", "close": "17:00"}],
            services=[{"name": "Boiler repair"}],
            googleUpdated=["hours"],
        ),
    )
    assert synced["changes"] == 2
    r = await client.get(f"/api/v1/local/locations/{loc['id']}/changes")
    changes = {c["field"]: c for c in r.json()["data"]}
    assert changes["hours"]["madeBy"] == "google"
    assert changes["services"]["madeBy"] == "owner"

    issues = (await client.get(f"/api/v1/local/locations/{loc['id']}/issues")).json()["data"]
    kinds = {i["kind"]: i for i in issues}
    assert "services_missing" not in kinds
    assert kinds["google_edits"]["severity"] == "high"

    r = await client.post(f"/api/v1/local/locations/{loc['id']}/changes/seen")
    assert r.status_code == 200
    issues = (await client.get(f"/api/v1/local/locations/{loc['id']}/issues")).json()["data"]
    assert "google_edits" not in {i["kind"] for i in issues}

    special = next(i for i in issues if i["kind"] == "special_hours_missing")
    r = await client.patch(f"/api/v1/local/issues/{special['id']}", json={"state": "dismissed"})
    assert r.json()["data"]["state"] == "dismissed"
    await sync(client, location(services=[{"name": "Boiler repair"}], hours=[{"day": "MONDAY"}]))
    issues = (await client.get(f"/api/v1/local/locations/{loc['id']}/issues")).json()["data"]
    assert next(i for i in issues if i["kind"] == "special_hours_missing")["state"] == "dismissed"


async def test_service_area_needs_a_centre(client, site, maps):
    loc = (await sync(client, location(lat=None, lng=None, isServiceArea=True)))["locations"][0]
    issues = (await client.get(f"/api/v1/local/locations/{loc['id']}/issues")).json()["data"]
    assert "scan_center_missing" in {i["kind"] for i in issues}

    r = await client.post(
        "/api/v1/local/scans", json={"locationId": loc["id"], "keyword": "plumber"}
    )
    assert r.status_code == 409

    r = await client.patch(
        f"/api/v1/local/locations/{loc['id']}", json={"scanCenterLat": 120, "scanCenterLng": 1}
    )
    assert r.status_code == 400
    r = await client.patch(f"/api/v1/local/locations/{loc['id']}", json={"scanCenterLat": 53.79})
    assert r.status_code == 400
    r = await client.patch(
        f"/api/v1/local/locations/{loc['id']}",
        json={"scanCenterLat": 53.79, "scanCenterLng": -1.75, "scanGrid": 5},
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["scanGrid"] == 5
    issues = (await client.get(f"/api/v1/local/locations/{loc['id']}/issues")).json()["data"]
    assert "scan_center_missing" not in {i["kind"] for i in issues}
    r = await client.patch(f"/api/v1/local/locations/{loc['id']}", json={"scanGrid": 6})
    assert r.status_code == 400


async def test_keywords_and_scans(client, site, maps):
    loc = (await sync(client, location()))["locations"][0]
    r = await client.post(
        f"/api/v1/local/locations/{loc['id']}/keywords",
        json=[
            {
                "text": "Emergency  Plumber",
                "importance": "high",
                "importanceReason": "#4 at the centre",
                "probeRank": 4,
                "probed": True,
            },
            {"text": "boiler repair", "importance": "medium"},
        ],
    )
    assert r.json()["data"] == {"inserted": 2, "updated": 0}
    r = await client.post(
        f"/api/v1/local/locations/{loc['id']}/keywords", json=[{"text": "x", "importance": "huge"}]
    )
    assert r.status_code == 400

    keywords = (await client.get(f"/api/v1/local/locations/{loc['id']}/keywords")).json()["data"]
    emergency = next(k for k in keywords if k["text"] == "emergency plumber")
    assert emergency["probeRank"] == 4 and emergency["probedAt"]
    assert "latestScan" not in emergency

    summary = (await client.get(f"/api/v1/local/locations/{loc['id']}/summary")).json()["data"]
    assert summary["keywords"] == 2 and summary["unscannedKeywords"] == 2

    r = await client.post(
        "/api/v1/local/scans", json={"locationId": loc["id"], "keywordId": emergency["id"]}
    )
    assert r.status_code == 202, r.text
    started = r.json()["data"]
    assert started["points"] == 49
    assert started["estimatedCostUsd"] == pytest.approx(0.0294)

    scan = await wait_scan(client, started["scan"]["id"])
    assert scan["status"] == "done", scan
    assert scan["arp"] == 2.0
    assert scan["foundPoints"] == 25
    assert scan["ownRanks"][:2] == [2, None]
    assert scan["solv"] == pytest.approx(25 / 49, abs=1e-4)
    assert scan["costMicros"] == 29400
    assert len(scan["results"]) == 49 + 25
    assert maps[0] == {"keyword": "emergency plumber", "points": 49, "refresh": False}

    r = await client.post(
        "/api/v1/local/scans",
        json={"locationId": loc["id"], "keyword": "emergency plumber", "skipCache": True},
    )
    await wait_scan(client, r.json()["data"]["scan"]["id"])
    assert maps[1]["refresh"] is True

    keywords = (await client.get(f"/api/v1/local/locations/{loc['id']}/keywords")).json()["data"]
    assert (
        next(k for k in keywords if k["text"] == "emergency plumber")["latestScan"]["status"]
        == "done"
    )

    competitors = (await client.get(f"/api/v1/local/locations/{loc['id']}/competitors")).json()[
        "data"
    ]
    assert competitors[0]["title"] == "FlowFix"
    assert competitors[0]["pointsAboveYou"] == 49
    assert competitors[0]["keywords"] == ["emergency plumber"]

    page = (await client.get("/api/v1/local/scans", params={"locationId": loc["id"]})).json()
    assert len(page["data"]) == 2

    summary = (await client.get(f"/api/v1/local/locations/{loc['id']}/summary")).json()["data"]
    assert summary["unscannedKeywords"] == 1
    assert summary["topCompetitor"]["title"] == "FlowFix"

    r = await client.patch(f"/api/v1/local/keywords/{emergency['id']}", json={"enabled": False})
    assert r.json()["data"]["enabled"] is False
    r = await client.delete(f"/api/v1/local/keywords/{emergency['id']}")
    assert r.status_code == 200


async def test_due_scans_pick_high_keywords_only(client, site, maps):
    from src.core.database import unit_of_work
    from src.local_seo.service import local_seo_service

    loc = (await sync(client, location()))["locations"][0]
    await client.post(
        f"/api/v1/local/locations/{loc['id']}/keywords",
        json=[{"text": "plumber", "importance": "high"}, {"text": "drains", "importance": "low"}],
    )
    async with unit_of_work() as db:
        due = [d for d in await local_seo_service.due_scans(db) if d[2] == loc["id"]]
    assert len(due) == 1
    await client.patch(f"/api/v1/local/locations/{loc['id']}", json={"scanSchedule": "off"})
    async with unit_of_work() as db:
        due = [d for d in await local_seo_service.due_scans(db) if d[2] == loc["id"]]
    assert due == []


async def test_reviews_metrics_and_search_terms(client, site, labels):
    loc = (await sync(client, location()))["locations"][0]
    now = datetime.now(UTC)
    r = await client.post(
        f"/api/v1/local/locations/{loc['id']}/sync/reviews",
        json={
            "reviews": [
                {
                    "gbpReviewId": "r1",
                    "rating": 2,
                    "text": "The quote doubled.",
                    "reviewer": "Hannah",
                    "postedAt": (now - timedelta(days=4)).isoformat(),
                },
                {
                    "gbpReviewId": "r2",
                    "rating": 5,
                    "text": "Fast fix.",
                    "reviewer": "Mo",
                    "postedAt": (now - timedelta(days=6)).isoformat(),
                    "reply": "Thanks Mo",
                    "repliedAt": now.isoformat(),
                },
            ]
        },
    )
    assert r.status_code == 200, r.text
    for _ in range(50):
        rows = (await client.get(f"/api/v1/local/locations/{loc['id']}/reviews")).json()["data"]
        if all(x.get("sentiment") for x in rows):
            break
        await asyncio.sleep(0.05)
    by_id = {x["gbpReviewId"]: x for x in rows}
    assert by_id["r1"]["sentiment"] == "negative" and by_id["r1"]["topics"] == ["price"]

    unanswered = (
        await client.get(
            f"/api/v1/local/locations/{loc['id']}/reviews", params={"unanswered": "true"}
        )
    ).json()["data"]
    assert [x["gbpReviewId"] for x in unanswered] == ["r1"]
    topic = (
        await client.get(f"/api/v1/local/locations/{loc['id']}/reviews", params={"topic": "price"})
    ).json()["data"]
    assert len(topic) == 1

    issues = {
        i["kind"]: i
        for i in (await client.get(f"/api/v1/local/locations/{loc['id']}/issues")).json()["data"]
    }
    assert issues["unanswered_reviews"]["severity"] == "high"
    assert "reviews_stale" not in issues

    r = await client.patch(
        f"/api/v1/local/reviews/{by_id['r1']['id']}", json={"replyDraft": "Hi Hannah, sorry."}
    )
    assert r.json()["data"]["replyDraft"] == "Hi Hannah, sorry."

    day = now.date()
    r = await client.post(
        f"/api/v1/local/locations/{loc['id']}/sync/metrics",
        json={
            "rows": [
                {"day": (day - timedelta(days=i)).isoformat(), "calls": 5, "directions": 2}
                for i in range(1, 40)
            ]
        },
    )
    assert r.json()["data"]["inserted"] == 39
    metrics = (
        await client.get(f"/api/v1/local/locations/{loc['id']}/metrics", params={"days": 30})
    ).json()["data"]
    assert len(metrics) == 30

    r = await client.post(
        f"/api/v1/local/locations/{loc['id']}/sync/search-terms",
        json={
            "month": "2026-09-14",
            "rows": [
                {"term": "plumber leeds", "impressions": 260},
                {"term": "boiler", "belowThreshold": 15},
            ],
        },
    )
    assert r.json()["data"]["inserted"] == 2
    terms = (await client.get(f"/api/v1/local/locations/{loc['id']}/search-terms")).json()
    assert terms["data"][0]["term"] == "plumber leeds"
    assert terms["data"][0]["month"] == "2026-09-01"

    state = (await client.get("/api/v1/local/sync/state")).json()["data"]
    assert state[0]["lastSearchTermMonth"] == "2026-09-01"
    assert state[0]["lastMetricDay"] == (day - timedelta(days=1)).isoformat()

    summary = (await client.get(f"/api/v1/local/locations/{loc['id']}/summary")).json()["data"]
    assert summary["reviews"] == 2 and summary["negativeUnanswered"] == 1
    assert summary["callsRecent"] in (5 * 27, 5 * 28)


async def test_routes_hidden_when_disabled(client, site, monkeypatch):
    from src.settings import settings

    monkeypatch.setattr(settings, "local_seo_enabled", False)
    r = await client.get("/api/v1/local/locations")
    assert r.status_code == 404
    r = await client.get("/api/v1/server")
    assert r.json()["data"]["localSeoEnabled"] is False


async def test_other_site_cannot_read_locations(client, site, email):
    loc = (await sync(client, location()))["locations"][0]
    r = await client.post("/api/v1/sites", json={"domain": "other.example.com", "name": "Other"})
    client.headers["x-meelu-site"] = r.json()["data"]["id"]
    r = await client.get(f"/api/v1/local/locations/{loc['id']}")
    assert r.status_code == 404
