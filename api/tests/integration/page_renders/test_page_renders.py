import pytest

from tests.conftest import signup
from tests.integration.technical_seo.conftest import seed_pages, user_id_of

ORIGIN = "https://render.example.com"


@pytest.fixture(autouse=True)
def mount_routers():
    from src.app import app
    from src.page_renders.endpoints import router as render_router

    mounted = any(
        str(getattr(r, "path", "")).startswith("/api/v1/site/page-renders") for r in app.routes
    )
    if not mounted:
        app.include_router(render_router, prefix="/api/v1")


def page(url, **facts):
    return {"url": f"{ORIGIN}{url}", "in_sitemap": True, "inlinks": 1, **facts}


async def prepare(client, email):
    await signup(client, email)
    user_id = await user_id_of(email)
    r = await client.post(
        "/api/v1/sites",
        json={"markets": ["US"], "domain": "render.example.com", "name": "Render Example"},
    )
    assert r.status_code == 201, r.text
    site = r.json()["data"]
    pages = await seed_pages(
        site["id"],
        user_id,
        [
            page(
                "/",
                page_type="money",
                depth=0,
                inlinks=5,
                title="Home",
                word_count=30,
                content_hash="h-home",
            ),
            page(
                "/app", page_type="utility", depth=1, title=None, word_count=5, content_hash="h-app"
            ),
            page(
                "/docs",
                page_type="support",
                depth=1,
                title="Docs",
                word_count=800,
                content_hash="h-docs",
            ),
            page("/dead", status=404, shallow=True),
            page("/private", blocked_by_robots=True),
        ],
    )
    return site, pages


async def test_status_counts_renders_per_device(client, email):
    site, pages = await prepare(client, email)
    home = pages[f"{ORIGIN}/"]

    r = await client.get("/api/v1/site/page-renders/status")
    assert r.status_code == 200, r.text
    status = r.json()["data"]["status"]
    assert status["device"] == "desktop"
    assert status["renderedPages"] == 0
    assert status["eligiblePages"] == 3
    assert status["pendingPages"] == 3

    r = await client.post(
        "/api/v1/site/page-renders",
        json={"pageId": home, "device": "mobile", "renderedFromHash": None, "wordCount": 30},
    )
    assert r.status_code == 201, r.text

    r = await client.get("/api/v1/site/page-renders/status", params={"device": "mobile"})
    assert r.json()["data"]["status"]["renderedPages"] == 1
    r = await client.get("/api/v1/site/page-renders/status")
    assert r.json()["data"]["status"]["renderedPages"] == 0
    r = await client.get("/api/v1/site/page-renders/status", params={"device": "tablet"})
    assert r.status_code == 400


async def test_due_sample_skips_pages_rendered_from_their_current_content(client, email):
    from src.core.database import unit_of_work
    from src.page_renders.repository import site_page_renders
    from src.page_renders.schemas import PageRenderCreateRequest
    from src.page_renders.service import page_render_service

    site, pages = await prepare(client, email)
    async with unit_of_work() as db:
        due = await page_render_service.due_sample(db, site["id"], "mobile", 50)
    assert {c.url for c in due} == {f"{ORIGIN}/", f"{ORIGIN}/app", f"{ORIGIN}/docs"}
    assert due[0].url == f"{ORIGIN}/"

    home = next(c for c in due if c.url == f"{ORIGIN}/")
    async with unit_of_work() as db:
        await site_page_renders.upsert(
            db,
            await user_id_of(email),
            site["id"],
            PageRenderCreateRequest.model_validate(
                {"pageId": home.page_id, "device": "mobile", "renderedFromHash": home.content_hash}
            ),
        )
        again = await page_render_service.due_sample(db, site["id"], "mobile", 50)
        capped = await page_render_service.due_sample(db, site["id"], "desktop", 1)
    assert f"{ORIGIN}/" not in {c.url for c in again}
    assert len(capped) == 1


async def test_page_render_upsert_read_and_delete(client, email):
    site, pages = await prepare(client, email)
    page_id = pages[f"{ORIGIN}/app"]

    r = await client.get("/api/v1/site/page-renders", params={"pageId": page_id})
    assert r.status_code == 404

    body = {
        "pageId": page_id,
        "renderedFromHash": "abc",
        "finalUrl": f"{ORIGIN}/app",
        "title": "Rendered App",
        "h1": ["Welcome"],
        "wordCount": 640,
        "internalLinks": 42,
        "schemaTypes": ["WebPage"],
        "consoleErrors": 2,
        "consoleSamples": [{"level": "error", "text": "Uncaught TypeError"}],
        "failedRequests": 1,
        "failedSamples": [{"url": f"{ORIGIN}/api/data", "status": 500}],
        "jsBytes": 2_100_000,
        "totalBytes": 3_000_000,
        "requestCount": 88,
        "thirdPartyHosts": ["cdn.example.net"],
        "status": 200,
        "settleReason": "idle",
        "internalLinkUrls": [f"{ORIGIN}/", f"{ORIGIN}/docs"],
        "images": [{"src": f"{ORIGIN}/hero.png", "alt": "Hero"}, {"src": f"{ORIGIN}/b.png"}],
        "hreflang": {"en": f"{ORIGIN}/app", "x-default": f"{ORIGIN}/app"},
        "overlayCoverage": 0.62,
        "serviceWorker": True,
        "htmlPath": "/tmp/render.html",
    }
    r = await client.post("/api/v1/site/page-renders", json=body)
    assert r.status_code == 201, r.text
    saved = r.json()["data"]
    assert saved["pageId"] == page_id
    assert saved["title"] == "Rendered App"
    assert saved["wordCount"] == 640
    assert saved["consoleSamples"] == [{"level": "error", "text": "Uncaught TypeError"}]
    assert saved.get("renderError") is None
    assert saved["userAgentProfile"] == "googlebot"
    assert saved["device"] == "desktop"
    assert saved.get("hiddenWordCount") is None
    assert saved["status"] == 200
    assert saved["settleReason"] == "idle"
    assert saved["internalLinkUrls"] == [f"{ORIGIN}/", f"{ORIGIN}/docs"]
    assert saved["images"] == [
        {"src": f"{ORIGIN}/hero.png", "alt": "Hero"},
        {"src": f"{ORIGIN}/b.png"},
    ]
    assert saved["hreflang"] == {"en": f"{ORIGIN}/app", "x-default": f"{ORIGIN}/app"}
    assert saved["overlayCoverage"] == pytest.approx(0.62)
    assert saved["serviceWorker"] is True
    assert saved["mixedContentActive"] == 0
    first_id = saved["id"]

    r = await client.post(
        "/api/v1/site/page-renders",
        json={
            "pageId": page_id,
            "device": "mobile",
            "title": "Rendered App on a phone",
            "hiddenWordCount": 240,
            "hiddenInternalLinks": 12,
            "viewportOverflowPx": 48,
            "smallTapTargets": 7,
        },
    )
    assert r.status_code == 201, r.text
    mobile = r.json()["data"]
    assert mobile["id"] != first_id
    assert mobile["device"] == "mobile"
    assert mobile["hiddenWordCount"] == 240
    assert mobile["hiddenInternalLinks"] == 12
    assert mobile["viewportOverflowPx"] == 48
    assert mobile["smallTapTargets"] == 7

    r = await client.get(
        "/api/v1/site/page-renders", params={"pageId": page_id, "device": "mobile"}
    )
    assert r.json()["data"]["title"] == "Rendered App on a phone"
    r = await client.get("/api/v1/site/page-renders", params={"pageId": page_id})
    assert r.json()["data"]["title"] == "Rendered App"

    r = await client.post(
        "/api/v1/site/page-renders",
        json={"pageId": page_id, "renderError": "timed out", "userAgentProfile": "ai_bot"},
    )
    assert r.status_code == 201, r.text
    again = r.json()["data"]
    assert again["id"] == first_id
    assert again["renderError"] == "timed out"
    assert again["wordCount"] == 0
    assert again.get("title") is None

    r = await client.get("/api/v1/site/page-renders", params={"pageId": page_id})
    assert r.status_code == 200
    assert r.json()["data"]["renderError"] == "timed out"

    r = await client.post("/api/v1/site/page-renders", json={"pageId": "pg_nope"})
    assert r.status_code == 404

    r = await client.delete("/api/v1/site/page-renders", params={"pageId": page_id})
    assert r.status_code == 204
    r = await client.get("/api/v1/site/page-renders", params={"pageId": page_id})
    assert r.status_code == 404
    r = await client.get(
        "/api/v1/site/page-renders", params={"pageId": page_id, "device": "mobile"}
    )
    assert r.status_code == 200
    r = await client.delete(
        "/api/v1/site/page-renders", params={"pageId": page_id, "device": "mobile"}
    )
    assert r.status_code == 204
