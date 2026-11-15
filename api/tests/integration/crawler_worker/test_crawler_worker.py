import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from sqlalchemy import select, update

from tests.conftest import clear_crawls, signup

SITE: dict[str, tuple[int, str, str]] = {}
TOKENS: dict[str, str | None] = {}


def page(title: str, body: str) -> str:
    return f"<html><head><title>{title}</title></head><body><main>{body}</main></body></html>"


def build_site(base: str) -> None:
    SITE.clear()
    SITE["/robots.txt"] = (
        200,
        "text/plain",
        f"User-agent: *\nDisallow: /private\nSitemap: {base}/sitemap.xml\n",
    )
    SITE["/sitemap.xml"] = (
        200,
        "application/xml",
        '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{base}{p}</loc></url>" for p in ("/", "/a", "/b", "/old", "/gone"))
        + "</urlset>",
    )
    SITE["/"] = (
        200,
        "text/html",
        page("Home", '<p>Welcome</p><a href="/a">A</a><a href="/private/x">P</a>'),
    )
    SITE["/a"] = (200, "text/html", page("Page A", "<p>Alpha text about tomatoes.</p>"))
    SITE["/b"] = (200, "text/html", page("Page B", '<p>Bravo text.</p><a href="/c">C</a>'))
    SITE["/c"] = (200, "text/html", page("Page C", "<p>Charlie, found only by a link.</p>"))
    SITE["/gone"] = (404, "text/html", page("Not found", "<p>Missing</p>"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        TOKENS[path] = self.headers.get("x-meelu-crawl")
        if path == "/old":
            self.send_response(301)
            self.send_header("location", "/a")
            self.end_headers()
            return
        status, kind, body = SITE.get(path, (404, "text/html", "missing"))
        data = body.encode()
        self.send_response(status)
        self.send_header("content-type", kind)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_HEAD(self):
        self.send_response(404)
        self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


@pytest.fixture(autouse=True)
def crawler_env(monkeypatch):
    from src.crawler_worker.settings import crawler_settings

    monkeypatch.setenv("MEELU_CRAWL_ALLOW_PRIVATE", "1")
    monkeypatch.setenv("MEELU_CRAWL_BROWSER", "0")
    monkeypatch.setenv("MEELU_CRAWL_HEARTBEAT_SECONDS", "0")
    crawler_settings.cache_clear()
    yield
    crawler_settings.cache_clear()


@pytest.fixture
async def site(client, email, server):
    from src.core.database import unit_of_work
    from src.sites.models.site import Site

    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "crawl.example.com", "name": "Crawl"}
    )
    assert r.status_code == 201, r.text
    data = r.json()["data"]
    build_site(server)
    async with unit_of_work() as db:
        await db.execute(update(Site).where(Site.id == data["id"]).values(domain=server))
    await clear_crawls(data["id"])
    return data


async def queue_and_run(site_id: str, trigger: str = "user"):
    from src.core.database import unit_of_work
    from src.crawl_jobs.repository import site_crawl_jobs
    from src.crawl_jobs.service import crawl_job_service
    from src.crawler_worker.job import run_job
    from src.sites.models.site import Site

    async with unit_of_work() as db:
        owner = (await db.execute(select(Site.user_id).where(Site.id == site_id))).scalar_one()
        opened = await site_crawl_jobs.open(db, owner, site_id, trigger=trigger, sitemap_urls=[])
        assert opened is not None
    async with unit_of_work() as db:
        plan = await crawl_job_service.claim(db, owner, site_id, opened.id)
    assert plan.job.id == opened.id
    out = await run_job(plan)
    async with unit_of_work() as db:
        job = await site_crawl_jobs.get(db, site_id, opened.id)
    return out, job


async def pages_by_url(site_id: str):
    from src.core.database import unit_of_work
    from src.site_pages.models.site_page import SitePage

    async with unit_of_work() as db:
        rows = (
            (await db.execute(select(SitePage).where(SitePage.site_id == site_id))).scalars().all()
        )
        return {p.url.split("/", 3)[-1] if p.url.count("/") > 2 else "": p for p in rows}


async def versions(site_id: str):
    from src.core.database import unit_of_work
    from src.site_pages.models.site_page_version import SitePageVersion

    async with unit_of_work() as db:
        return (
            (
                await db.execute(
                    select(SitePageVersion)
                    .where(SitePageVersion.site_id == site_id)
                    .order_by(SitePageVersion.seq)
                )
            )
            .scalars()
            .all()
        )


async def stored_urls(site_id: str) -> set[str]:
    from src.core.database import unit_of_work
    from src.site_pages.models.site_page import SitePage

    async with unit_of_work() as db:
        rows = await db.execute(
            select(SitePage.url).where(
                SitePage.site_id == site_id, SitePage.blocked_by_robots.is_(False)
            )
        )
        return {r[0] for r in rows}


async def age_pages(site_id: str, hours: float):
    from src.core.database import unit_of_work
    from src.site_pages.models.site_page import SitePage

    async with unit_of_work() as db:
        await db.execute(
            update(SitePage)
            .where(SitePage.site_id == site_id)
            .values(last_crawled_at=datetime.now(UTC) - timedelta(hours=hours))
        )


async def test_a_crawl_saves_pages_redirects_errors_and_first_versions(site, client):
    out, job = await queue_and_run(site["id"])

    assert job.status == "completed", job.error
    assert out.complete is True
    pages = await pages_by_url(site["id"])
    assert pages["a"].title == "Page A"
    assert pages["c"].title == "Page C"
    assert pages["c"].in_sitemap is False
    assert pages["old"].redirect_final.endswith("/a")
    assert pages["old"].shallow_reason == "redirect"
    assert pages["gone"].status == 404
    assert pages["private/x"].blocked_by_robots is True

    saved = await versions(site["id"])
    assert {v.url.rsplit("/", 1)[-1] for v in saved} >= {"a", "b", "c", "gone"}
    assert all(v.changed_fields == ["new"] for v in saved)

    r = await client.get(
        "/api/v1/site/page-versions",
        headers={"x-meelu-site": site["id"]},
        params={"changedField": "new"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["pagination"]["total"] == len(saved)


async def test_pages_read_in_the_last_12_hours_are_skipped_and_kept(site):
    await queue_and_run(site["id"])
    before = await pages_by_url(site["id"])
    first_versions = len(await versions(site["id"]))

    out, job = await queue_and_run(site["id"], trigger="schedule")

    assert job.status == "completed", job.error
    assert out.skipped >= 4
    assert out.fetched == 0
    assert any("skipped" in note for note in job.notes)
    after = await pages_by_url(site["id"])
    assert set(after) == set(before)
    assert len(await versions(site["id"])) == first_versions


async def test_a_changed_page_gets_a_new_version_naming_the_change(site, server):
    await queue_and_run(site["id"])
    await age_pages(site["id"], 13)
    SITE["/a"] = (200, "text/html", page("Page A, updated", "<p>Alpha text about peppers now.</p>"))

    out, job = await queue_and_run(site["id"])

    assert job.status == "completed", job.error
    assert out.counts["changed"] >= 1
    changed = [v for v in await versions(site["id"]) if v.changed_fields != ["new"]]
    assert len(changed) == 1
    assert changed[0].url.endswith("/a")
    assert set(changed[0].changed_fields) == {"body", "static", "title"}
    assert changed[0].title == "Page A, updated"
    assert "peppers" in changed[0].body_text
    assert changed[0].crawl_job_id == job.id


async def prune_page(site_id: str, suffix: str) -> int:
    from src.core.database import unit_of_work
    from src.site_pages.models.site_page import SitePage
    from src.site_pages.service import site_page_service
    from src.sites.models.site import Site

    async with unit_of_work() as db:
        owner = (await db.execute(select(Site.user_id).where(Site.id == site_id))).scalar_one()
        await db.execute(
            update(SitePage)
            .where(SitePage.site_id == site_id, SitePage.url.endswith(suffix))
            .values(visited=False)
        )
        return (await site_page_service.prune(db, owner, site_id)).deleted


async def test_a_removed_page_keeps_its_history_and_picks_it_up_when_it_returns(site):
    await queue_and_run(site["id"])
    first_id = (await pages_by_url(site["id"]))["c"].id

    assert await prune_page(site["id"], "/c") == 1

    assert "c" not in await pages_by_url(site["id"])
    c_history = [v for v in await versions(site["id"]) if v.url.endswith("/c")]
    assert [v.changed_fields for v in c_history] == [["new"], ["removed"]]
    assert all(v.page_id is None for v in c_history)
    assert c_history[1].title == "Page C"

    await age_pages(site["id"], 13)
    out, job = await queue_and_run(site["id"])

    assert job.status == "completed", job.error
    back = (await pages_by_url(site["id"]))["c"]
    assert back.id != first_id
    c_history = [v for v in await versions(site["id"]) if v.url.endswith("/c")]
    assert [v.changed_fields for v in c_history] == [["new"], ["removed"], ["returned"]]
    assert all(v.page_id == back.id for v in c_history)


async def test_a_page_version_records_its_internal_links(site):
    await queue_and_run(site["id"])

    saved = {v.url.rsplit("/", 1)[-1]: v for v in await versions(site["id"])}
    assert [u.rsplit("/", 1)[-1] for u in saved["b"].internal_link_urls] == ["c"]
    assert saved["a"].internal_link_urls == []
    assert saved["old"].internal_link_urls == []

    await age_pages(site["id"], 13)
    SITE["/b"] = (200, "text/html", page("Page B", '<p>Bravo text.</p><a href="/a">A</a>'))
    out, job = await queue_and_run(site["id"])

    assert job.status == "completed", job.error
    b_changes = [
        v
        for v in await versions(site["id"])
        if v.url.endswith("/b") and v.changed_fields != ["new"]
    ]
    assert len(b_changes) == 1
    assert "links" in b_changes[0].changed_fields
    assert [u.rsplit("/", 1)[-1] for u in b_changes[0].internal_link_urls] == ["a"]


async def test_a_page_read_without_a_browser_keeps_the_same_static_text(site):
    await queue_and_run(site["id"])

    pages = await pages_by_url(site["id"])
    assert pages["a"].static_body_text == pages["a"].body_text
    a_version = next(v for v in await versions(site["id"]) if v.url.endswith("/a"))
    assert a_version.static_body_text == a_version.body_text


def chromium_available() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


@pytest.mark.skipif(not chromium_available(), reason="Chromium is not installed")
async def test_text_added_by_javascript_is_kept_apart_from_the_static_text(site, monkeypatch):
    from src.crawler_worker.settings import crawler_settings

    monkeypatch.setenv("MEELU_CRAWL_BROWSER", "1")
    crawler_settings.cache_clear()
    injected = " ".join(f"word{i}" for i in range(80))
    SITE["/a"] = (
        200,
        "text/html",
        page("Page A", "<p>Server text.</p>")
        + f"<script>document.querySelector('main').insertAdjacentHTML('beforeend', '<p>{injected}</p>')</script>",
    )

    out, job = await queue_and_run(site["id"])

    assert job.status == "completed", job.error
    a = (await pages_by_url(site["id"]))["a"]
    assert "word79" in a.body_text
    assert "Server text." in a.static_body_text
    assert "word79" not in a.static_body_text


async def test_the_schedule_opens_jobs_only_for_sites_due(site):
    from src.core.database import unit_of_work
    from src.crawl_jobs.repository import site_crawl_jobs
    from src.crawl_jobs.service import crawl_job_service
    from src.sites.models.site import Site

    async with unit_of_work() as db:
        await db.execute(
            update(Site)
            .where(Site.id == site["id"])
            .values(last_crawled_at=datetime.now(UTC) - timedelta(hours=1))
        )
        opened = await crawl_job_service.schedule_due(db, 24)
    assert site["id"] not in {j.site_id for j in opened}

    async with unit_of_work() as db:
        await db.execute(
            update(Site)
            .where(Site.id == site["id"])
            .values(last_crawled_at=datetime.now(UTC) - timedelta(hours=25))
        )
        opened = await crawl_job_service.schedule_due(db, 24)
        again = await crawl_job_service.schedule_due(db, 24)
        active = await site_crawl_jobs.active(db, site["id"])
    assert site["id"] in {j.site_id for j in opened}
    assert site["id"] not in {j.site_id for j in again}
    assert active.trigger == "schedule"


async def test_every_crawl_request_carries_the_sites_crawl_token(site, client):
    TOKENS.clear()
    await queue_and_run(site["id"])

    r = await client.get("/api/v1/site/crawl-token", headers={"x-meelu-site": site["id"]})
    assert r.status_code == 200, r.text
    token = r.json()["data"]["token"]
    assert token.startswith("mlc_") and len(token) > 40
    assert r.json()["data"]["header"] == "X-Meelu-Crawl"
    for path in ("/robots.txt", "/sitemap.xml", "/a", "/c"):
        assert TOKENS[path] == token, path


async def test_a_crawl_adds_no_new_pages_past_the_plans_page_limit(site, monkeypatch):
    from dataclasses import replace

    from src.core.database import unit_of_work
    from src.sites.models.site import Site
    from src.subscription import access
    from src.subscription.models.account_subscription import AccountSubscription

    monkeypatch.setattr(access, "FREE_PLAN", replace(access.FREE_PLAN, pages_per_site=2))
    async with unit_of_work() as db:
        owner = (await db.execute(select(Site.user_id).where(Site.id == site["id"]))).scalar_one()
        await db.execute(
            update(AccountSubscription)
            .where(AccountSubscription.user_id == owner)
            .values(status="expired")
        )

    out, job = await queue_and_run(site["id"])

    assert out.sitemap_complete is False
    assert out.complete is False
    assert any("This website reached its 2-page limit." in n for n in out.notes)
    kept = await stored_urls(site["id"])
    assert len(kept) == 2

    await age_pages(site["id"], 24)
    out, job = await queue_and_run(site["id"])
    assert out.fetched >= 2
    assert await stored_urls(site["id"]) == kept

    async with unit_of_work() as db:
        await db.execute(
            update(AccountSubscription)
            .where(AccountSubscription.user_id == owner)
            .values(status="active")
        )
    await age_pages(site["id"], 24)
    out, job = await queue_and_run(site["id"])
    assert job.status == "completed", job.error
    assert out.sitemap_complete is True
    assert not any("-page limit" in n for n in out.notes)
