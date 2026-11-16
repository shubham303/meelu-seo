import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.new_agents import not_in_google, something_broke
from src.core.database import unit_of_work
from src.seo.site_search.service import site_search_service
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of


def ctx(site, user_id, since=None):
    return CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=since)


def url_of(site, path):
    return f"https://{site['domain']}{path}"


async def add_page(db, site, user_id, path, inlinks=0, robots=None):
    page_id = f"pg_{uuid.uuid4().hex[:10]}"
    await db.execute(
        text(
            "insert into site_pages (id, user_id, site_id, url, status, title, inlinks,"
            " robots_directives) values (:id, :u, :s, :url, 200, :t, :n, :r)"
        ),
        {
            "id": page_id,
            "u": user_id,
            "s": site["id"],
            "url": url_of(site, path),
            "t": path,
            "n": inlinks,
            "r": robots,
        },
    )
    return page_id


async def add_status(db, site, user_id, page_id, state, canonical=None, coverage=None):
    await db.execute(
        text(
            "insert into site_page_index_status (id, user_id, site_id, page_id, index_state,"
            " coverage_state, google_canonical, last_crawl_time, index_checked_at)"
            " values (:id, :u, :s, :p, :st, :cov, :can, now() - interval '20 days', now())"
        ),
        {
            "id": f"pis_{uuid.uuid4().hex[:10]}",
            "u": user_id,
            "s": site["id"],
            "p": page_id,
            "st": state,
            "cov": coverage,
            "can": canonical,
        },
    )


async def add_clicks(db, site, user_id, path, clicks, impressions):
    await db.execute(
        text(
            "insert into site_search_page_daily (id, user_id, site_id, day, page, clicks,"
            " impressions, position) values (:id, :u, :s, :d, :p, :c, :i, 5)"
        ),
        {
            "id": f"spd_{uuid.uuid4().hex[:10]}",
            "u": user_id,
            "s": site["id"],
            "d": date.today() - timedelta(days=2),
            "p": url_of(site, path),
            "c": clicks,
            "i": impressions,
        },
    )


async def add_version(db, site, user_id, page_id, path, captured_at, fields, **state):
    values = {
        "status": 200,
        "title": path,
        "h1": [path],
        "canonical": None,
        "robots": None,
        "schema": [],
        "words": 800,
        "links": [f"https://{site['domain']}/l{i}" for i in range(20)],
    }
    values.update(state)
    await db.execute(
        text(
            "insert into site_page_versions (id, user_id, site_id, page_id, url, captured_at,"
            " changed_fields, status, title, h1, canonical, robots_directives, schema_types,"
            " word_count, internal_link_urls) values (:id, :u, :s, :p, :url, :at, :f, :status,"
            " :title, :h1, :canonical, :robots, :schema, :words, :links)"
        ),
        {
            "id": f"spv_{uuid.uuid4().hex[:10]}",
            "u": user_id,
            "s": site["id"],
            "p": page_id,
            "url": url_of(site, path),
            "at": captured_at,
            "f": fields,
            **values,
        },
    )


async def test_not_in_google_lists_important_pages_google_left_out(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        assert (await not_in_google.check(db, ctx(site, user_id))).work is False

        pricing = await add_page(db, site, user_id, "/pricing", inlinks=12)
        guide = await add_page(db, site, user_id, "/guide", inlinks=3)
        indexed = await add_page(db, site, user_id, "/about")
        hidden = await add_page(db, site, user_id, "/thanks", robots="noindex")
        copy = await add_page(db, site, user_id, "/pricing-copy")
        await add_status(
            db,
            site,
            user_id,
            pricing,
            "crawled-not-indexed",
            coverage="Crawled - currently not indexed",
        )
        await add_status(db, site, user_id, guide, "discovered")
        await add_status(db, site, user_id, indexed, "indexed")
        await add_status(db, site, user_id, hidden, "excluded")
        await add_status(db, site, user_id, copy, "indexed", canonical=url_of(site, "/pricing"))
        await add_clicks(db, site, user_id, "/pricing", 40, 900)

    async with unit_of_work() as db:
        result = await not_in_google.check(db, ctx(site, user_id))
    assert result.work is True
    found = result.context.splitlines()[1:]
    assert [line.split(" · ")[0] for line in found] == [
        f"- {url_of(site, '/pricing')}",
        f"- {url_of(site, '/guide')}",
        f"- {url_of(site, '/pricing-copy')}",
    ]
    assert "Crawled - currently not indexed" in found[0]
    assert "40 clicks" in found[0]
    assert f"Google picked {url_of(site, '/pricing')}" in found[2]

    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into seo_suggestions (id, user_id, site_id, title, suggestion, evidence,"
                " urls, fingerprint) values (:id, :u, :s, 'Pricing is not in Google', 'x', 'y',"
                " array[:url], :fp)"
            ),
            {
                "id": f"sug_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "url": url_of(site, "/pricing"),
                "fp": uuid.uuid4().hex,
            },
        )
    async with unit_of_work() as db:
        again = await not_in_google.check(db, ctx(site, user_id))
        later = await not_in_google.check(
            db, ctx(site, user_id, datetime.now(UTC) + timedelta(hours=1))
        )
    assert [line.split(" · ")[0] for line in again.context.splitlines()[1:]] == [
        f"- {url_of(site, '/guide')}",
        f"- {url_of(site, '/pricing-copy')}",
    ]
    assert later.work is False


async def test_inspection_targets_put_changed_and_searched_pages_first(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        fresh = await add_page(db, site, user_id, "/fresh", inlinks=50)
        changed = await add_page(db, site, user_id, "/changed")
        await add_page(db, site, user_id, "/never-a", inlinks=1)
        await add_page(db, site, user_id, "/never-b", inlinks=2)
        await add_status(db, site, user_id, fresh, "indexed")
        await add_status(db, site, user_id, changed, "indexed")
        await add_version(
            db,
            site,
            user_id,
            changed,
            "/changed",
            datetime.now(UTC) + timedelta(minutes=5),
            ["title"],
        )
        await add_clicks(db, site, user_id, "/never-a", 1, 500)

    async with unit_of_work() as db:
        targets = await site_search_service.inspection_targets(db, user_id, site["id"], 10)
    assert targets.urls == [
        url_of(site, "/never-a"),
        url_of(site, "/never-b"),
        url_of(site, "/changed"),
    ]


async def test_something_broke_reports_harmful_changes_with_clicks_first(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    before = datetime.now(UTC) - timedelta(days=3)
    after = datetime.now(UTC) - timedelta(hours=2)
    async with unit_of_work() as db:
        blog = await add_page(db, site, user_id, "/blog", inlinks=4)
        pricing = await add_page(db, site, user_id, "/pricing", inlinks=9)
        fine = await add_page(db, site, user_id, "/fine")
        gone = await add_page(db, site, user_id, "/gone")
        for page_id, path in (
            (blog, "/blog"),
            (pricing, "/pricing"),
            (fine, "/fine"),
            (gone, "/gone"),
        ):
            await add_version(db, site, user_id, page_id, path, before, ["new"], schema=["Product"])
        await add_version(
            db,
            site,
            user_id,
            pricing,
            "/pricing",
            after,
            ["robots_directives", "title"],
            robots="noindex, follow",
            title=None,
            schema=["Product"],
        )
        await add_version(
            db,
            site,
            user_id,
            blog,
            "/blog",
            after,
            ["canonical", "body"],
            canonical=url_of(site, "/"),
            words=100,
            links=["x"],
        )
        await add_version(
            db,
            site,
            user_id,
            fine,
            "/fine",
            after,
            ["title"],
            title="Better title",
            schema=["Product"],
        )
        await add_version(
            db, site, user_id, None, "/gone", after, ["removed"], status=None, schema=[]
        )
        await add_clicks(db, site, user_id, "/pricing", 120, 3000)
        await add_clicks(db, site, user_id, "/blog", 15, 400)

    async with unit_of_work() as db:
        result = await something_broke.check(
            db, ctx(site, user_id, datetime.now(UTC) - timedelta(days=1))
        )
    assert result.work is True
    found = result.context.splitlines()[1:]
    assert [line.split(" · ")[0] for line in found] == [
        f"- {url_of(site, '/pricing')}",
        f"- {url_of(site, '/blog')}",
        f"- {url_of(site, '/gone')}",
    ]
    assert "a noindex was added" in found[0]
    assert "the title was removed" in found[0]
    assert "120 Google clicks" in found[0]
    assert f"the canonical tag now points to {url_of(site, '/')}" in found[1]
    assert "structured data disappeared: Product" in found[1]
    assert "internal links on the page fell from 20 to 1" in found[1]
    assert "the text shrank from 800 to 100 words" in found[1]
    assert "the page is gone from the site" in found[2]

    async with unit_of_work() as db:
        quiet = await something_broke.check(
            db, ctx(site, user_id, datetime.now(UTC) + timedelta(minutes=5))
        )
    assert quiet.work is False
    assert quiet.reason == "nothing_new"
