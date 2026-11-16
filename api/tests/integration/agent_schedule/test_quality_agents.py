import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.new_agents import page_speed, trust_check
from src.core.database import unit_of_work
from src.providers.errors import NoCreditsError
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of


def lighthouse(lcp_ms: float, cls: float, tbt_ms: float) -> dict:
    return {
        "categories": {"performance": {"score": 0.42 if lcp_ms > 2500 else 0.97}},
        "audits": {
            "largest-contentful-paint": {
                "numericValue": lcp_ms,
                "displayValue": f"{lcp_ms / 1000:.1f} s",
            },
            "cumulative-layout-shift": {"numericValue": cls, "displayValue": str(cls)},
            "total-blocking-time": {"numericValue": tbt_ms, "displayValue": f"{tbt_ms:.0f} ms"},
            "first-contentful-paint": {"numericValue": 1200, "displayValue": "1.2 s"},
            "speed-index": {"numericValue": 3000, "displayValue": "3.0 s"},
            "uses-optimized-images": {
                "title": "Efficiently encode images",
                "details": {"type": "opportunity", "overallSavingsMs": 1800},
            },
            "render-blocking-resources": {
                "title": "Eliminate render-blocking resources",
                "details": {"type": "opportunity", "overallSavingsMs": 600},
            },
            "uses-text-compression": {
                "title": "Enable text compression",
                "details": {"type": "opportunity", "overallSavingsMs": 0},
            },
        },
    }


async def add_page(db, site, user_id, path, **fields):
    page_id = f"pg_{uuid.uuid4().hex[:10]}"
    values = {
        "id": page_id,
        "u": user_id,
        "s": site["id"],
        "url": f"https://{site['domain']}{path}",
        "title": fields.get("title", path),
        "body": fields.get("body", "Some words about this page."),
        "words": fields.get("words", 120),
        "author": fields.get("author"),
        "ext": fields.get("external", "[]"),
    }
    await db.execute(
        text(
            "insert into site_pages (id, user_id, site_id, url, status, title, body_text,"
            " word_count, author, external_links)"
            " values (:id, :u, :s, :url, 200, :title, :body, :words, :author, cast(:ext as jsonb))"
        ),
        values,
    )
    if fields.get("page_type"):
        await db.execute(
            text(
                "insert into site_page_llm_extraction (id, user_id, site_id, page_id, page_type)"
                " values (:id, :u, :s, :p, :t)"
            ),
            {
                "id": f"px_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "p": page_id,
                "t": fields["page_type"],
            },
        )
    if fields.get("clicks"):
        await db.execute(
            text(
                "insert into site_search_page_daily (id, user_id, site_id, day, page, clicks,"
                " impressions, position) values (:id, :u, :s, :d, :p, :c, 100, 4)"
            ),
            {
                "id": f"spd_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "d": date.today() - timedelta(days=2),
                "p": values["url"],
                "c": fields["clicks"],
            },
        )
    return page_id


def ctx_for(site, user_id, since=None):
    return CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=since)


async def test_page_speed_measures_top_pages_and_reports_only_slow_ones(client, email, monkeypatch):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        home = await add_page(db, site, user_id, "/")
        await add_page(db, site, user_id, "/pricing", clicks=40)
        await add_page(db, site, user_id, "/blog/old", clicks=1)
        await db.execute(
            text(
                "insert into site_page_renders (id, user_id, site_id, page_id, device, rendered_at,"
                " js_bytes, total_bytes, request_count, largest_resource_url,"
                " largest_resource_bytes) values (:id, :u, :s, :p, 'mobile', now(), 900000,"
                " 3000000, 120, :big, 1500000)"
            ),
            {
                "id": f"rd_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "p": home,
                "big": f"https://{site['domain']}/hero.png",
            },
        )

    measured: list[str] = []

    async def fake(caller, url, strategy="mobile"):
        assert strategy == "mobile"
        assert caller.user_id == user_id
        measured.append(url)
        slow = url.endswith("/")
        return {
            "url": url,
            "strategy": strategy,
            "report": lighthouse(4200, 0.02, 90) if slow else lighthouse(1500, 0.01, 50),
        }

    monkeypatch.setattr(page_speed.seo_data, "lighthouse", fake)
    async with unit_of_work() as db:
        result = await page_speed.check(db, ctx_for(site, user_id))
    assert measured[0] == f"https://{site['domain']}/"
    assert measured[1] == f"https://{site['domain']}/pricing"
    assert len(measured) == 3
    assert result.work
    assert f"https://{site['domain']}/ · performance 42/100" in result.context
    assert "LCP 4.2 s" in result.context
    assert "Efficiently encode images (saves about 1.8 s)" in result.context
    assert "Enable text compression" not in result.context
    assert "878 KB of JavaScript" in result.context
    assert "hero.png" in result.context
    assert "/pricing ·" not in result.context

    async def fast(caller, url, strategy="mobile"):
        return {"url": url, "strategy": strategy, "report": lighthouse(1500, 0.01, 50)}

    monkeypatch.setattr(page_speed.seo_data, "lighthouse", fast)
    async with unit_of_work() as db:
        assert not (await page_speed.check(db, ctx_for(site, user_id))).work

    async def broke(caller, url, strategy="mobile"):
        raise NoCreditsError("out")

    monkeypatch.setattr(page_speed.seo_data, "lighthouse", broke)
    async with unit_of_work() as db:
        held = await page_speed.check(db, ctx_for(site, user_id))
    assert not held.work and held.reason == "no_credits"


async def test_page_speed_waits_for_pages(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        result = await page_speed.check(db, ctx_for(site, user_id))
    assert not result.work and result.reason == "no_pages"


def test_speed_report_survives_partial_reports():
    assert page_speed.speed_report("https://x.com/", None) is None
    assert page_speed.speed_report("https://x.com/", {"audits": "nope"}) is None
    report = page_speed.speed_report("https://x.com/", {"audits": {}})
    assert report is not None and report.score is None and not report.slow()


async def test_trust_check_reviews_changed_and_unreviewed_pages(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        await add_page(
            db,
            site,
            user_id,
            "/blog/descaling-guide",
            page_type="informational",
            clicks=30,
            author="Jane Doe",
            body="We tested ten kettles in our own kitchen over six weeks.",
            external='[{"url": "https://www.who.int/water", "region": "body"},'
            ' {"url": "https://twitter.com/shop", "region": "footer"}]',
        )
        pricing = await add_page(db, site, user_id, "/pricing", page_type="money", clicks=10)
        await add_page(db, site, user_id, "/about-us")
        await add_page(db, site, user_id, "/legal/terms", page_type="legal")

    async with unit_of_work() as db:
        first = await trust_check.check(db, ctx_for(site, user_id))
    assert first.work
    assert f"https://{site['domain']}/about-us" in first.context
    assert "/blog/descaling-guide" in first.context
    assert "author: Jane Doe" in first.context
    assert "outside sources linked: 1 (who.int)" in first.context
    assert "We tested ten kettles" in first.context
    assert "/pricing" in first.context
    assert "/legal/terms (title" not in first.context
    assert first.context.index("/blog/descaling-guide") < first.context.index("/pricing (title")

    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into site_agent_runs (id, user_id, site_id, agent_key, definition_version,"
                " status, finished_at) values (:id, :u, :s, 'trust-check', 1, 'done', now())"
            ),
            {"id": f"run_{uuid.uuid4().hex[:10]}", "u": user_id, "s": site["id"]},
        )
    later = datetime.now(UTC) + timedelta(seconds=1)
    async with unit_of_work() as db:
        assert not (await trust_check.check(db, ctx_for(site, user_id, since=later))).work

    async with unit_of_work() as db:
        await db.execute(
            text("update site_pages set content_changed_at = :t where id = :p"),
            {"t": later + timedelta(minutes=5), "p": pricing},
        )
        again = await trust_check.check(db, ctx_for(site, user_id, since=later))
    assert again.work
    assert "/pricing (title" in again.context
    assert "/blog/descaling-guide" not in again.context
