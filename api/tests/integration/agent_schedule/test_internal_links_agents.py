import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from src.agent_schedule import checks
from src.agent_schedule.checks import CheckContext
from src.agent_schedule.lineup import CHECKS
from src.core.database import unit_of_work
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of

LINK_CHECKS = (
    "orphan_pages",
    "unlinked_mentions",
    "money_links",
    "new_pages",
    "site_skeleton",
    "link_cleanup",
    "pillar_pages",
)

PAGES = {
    "/": {"page_type": "money", "inlinks": 8, "depth": 0},
    "/blog": {"page_type": "hub", "inlinks": 6, "depth": 1},
    "/blog/a": {"page_type": "informational", "inlinks": 5, "depth": 2, "word_count": 900},
    "/blog/b": {"page_type": "informational", "inlinks": 4, "depth": 2},
    "/blog/c": {"page_type": "informational", "inlinks": 3, "depth": 2},
    "/blog/new": {"page_type": "informational", "inlinks": 0, "depth": None, "new": True},
    "/pricing": {"page_type": "money", "inlinks": 0, "depth": None, "title": "Pricing plans"},
    "/contact": {"page_type": "utility", "inlinks": 0, "depth": None},
    "/guides/one": {"page_type": "informational", "inlinks": 2, "depth": 5},
    "/guides/two": {"page_type": "informational", "inlinks": 2, "depth": 2},
    "/guides/three": {"page_type": "informational", "inlinks": 2, "depth": 2},
    "/guides/four": {"page_type": "informational", "inlinks": 2, "depth": 2},
    "/old": {"page_type": None, "inlinks": 1, "depth": 2, "status": 301},
}


async def seed_pages(site, user_id: str, typed: bool) -> dict[str, str]:
    ids: dict[str, str] = {}
    async with unit_of_work() as db:
        for path, facts in PAGES.items():
            page_id = f"pg_{uuid.uuid4().hex[:10]}"
            ids[path] = page_id
            await db.execute(
                text(
                    "insert into site_pages (id, user_id, site_id, url, status, title, inlinks,"
                    " depth, word_count, redirect_to, created_at) values (:id, :u, :s, :url,"
                    " :status, :title, :inlinks, :depth, :words, :redirect, :created)"
                ),
                {
                    "id": page_id,
                    "u": user_id,
                    "s": site["id"],
                    "url": f"https://{site['domain']}{path}",
                    "status": facts.get("status", 200),
                    "title": facts.get("title", path),
                    "inlinks": facts["inlinks"],
                    "depth": facts["depth"],
                    "words": facts.get("word_count"),
                    "redirect": f"https://{site['domain']}/new-home"
                    if facts.get("status") == 301
                    else None,
                    "created": datetime.now(UTC)
                    - (timedelta(days=2) if facts.get("new") else timedelta(days=40)),
                },
            )
            if typed and facts["page_type"]:
                await db.execute(
                    text(
                        "insert into site_page_llm_extraction (id, user_id, site_id, page_id,"
                        " page_type, confidence) values (:id, :u, :s, :p, :t, 0.9)"
                    ),
                    {
                        "id": f"ple_{uuid.uuid4().hex[:10]}",
                        "u": user_id,
                        "s": site["id"],
                        "p": page_id,
                        "t": facts["page_type"],
                    },
                )
        await db.execute(
            text(
                "insert into site_page_links (id, user_id, site_id, src_page_id, dst_page_id,"
                " dst_url, region) values (:id, :u, :s, :src, :dst, :url, 'body')"
            ),
            {
                "id": f"spl_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "src": ids["/blog/a"],
                "dst": ids["/old"],
                "url": f"https://{site['domain']}/old",
            },
        )
    return ids


async def run_checks(site, user_id: str, since: datetime | None) -> dict:
    found = {}
    for name in LINK_CHECKS:
        async with unit_of_work() as db:
            found[name] = await (CHECKS.get(name) or getattr(checks, name))(
                db,
                CheckContext(
                    user_id=user_id, site_id=site["id"], domain=site["domain"], since=since
                ),
            )
    return found


async def test_link_checks_find_work_then_wait_for_changes(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])

    empty = await run_checks(site, user_id, None)
    assert not any(r.work for r in empty.values())
    for name in ("unlinked_mentions", "money_links", "site_skeleton"):
        assert empty[name].reason == "no_page_types"

    ids = await seed_pages(site, user_id, typed=True)
    first = await run_checks(site, user_id, None)
    assert all(first[name].work for name in LINK_CHECKS), {
        k: v.reason for k, v in first.items() if not v.work
    }

    orphans = first["orphan_pages"].context
    assert ids["/pricing"] in orphans
    assert ids["/guides/one"] in orphans
    assert ids["/contact"] not in orphans
    assert "/old" not in orphans

    mentions = first["unlinked_mentions"].context
    assert ids["/pricing"] in mentions and ids["/blog"] in mentions
    assert ids["/blog/a"] not in mentions

    money = first["money_links"].context
    assert ids["/pricing"] in money
    assert "3 informational and hub pages" in money or "4 informational and hub pages" in money

    fresh = first["new_pages"].context
    assert ids["/blog/new"] in fresh
    assert ids["/blog/a"] not in fresh
    assert "section /blog" in fresh

    skeleton = first["site_skeleton"].context
    assert "home → " in skeleton and "/contact" in skeleton

    cleanup = first["link_cleanup"].context
    assert ids["/old"] not in cleanup and "redirects to" not in cleanup

    pillars = first["pillar_pages"].context
    assert "/guides/ · 4 pages" in pillars
    assert "/blog/ ·" not in pillars
    assert "Search Console is not connected" in pillars

    later = datetime.now(UTC) + timedelta(minutes=1)
    quiet = await run_checks(site, user_id, later)
    assert not any(r.work for r in quiet.values())
    assert all(r.reason == "nothing_new" for r in quiet.values())


async def test_a_page_change_wakes_the_link_checks(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    ids = await seed_pages(site, user_id, typed=True)
    since = datetime.now(UTC) - timedelta(minutes=5)
    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into site_page_versions (id, user_id, site_id, page_id, url, captured_at,"
                " changed_fields) values (:id, :u, :s, :p, :url, now(), array['title'])"
            ),
            {
                "id": f"spv_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "p": ids["/pricing"],
                "url": f"https://{site['domain']}/pricing",
            },
        )
    woke = await run_checks(site, user_id, since)
    assert woke["orphan_pages"].work
    assert woke["site_skeleton"].work


async def test_suggested_targets_are_left_out(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    ids = await seed_pages(site, user_id, typed=True)
    async with unit_of_work() as db:
        job = f"sj_{uuid.uuid4().hex[:10]}"
        await db.execute(
            text(
                "insert into structure_jobs (id, user_id, site_id, prompt) values"
                " (:id, :u, :s, 'p')"
            ),
            {"id": job, "u": user_id, "s": site["id"]},
        )
        for src, dst, action in (
            ("/blog/a", "/pricing", "create"),
            ("/", "/contact", "create"),
            ("/contact", "/", "create"),
            ("/blog/a", "/old", "delete"),
        ):
            await db.execute(
                text(
                    "insert into link_suggestions (id, user_id, site_id, job_id, from_page_id,"
                    " to_page_id, action, suggestion) values (:id, :u, :s, :j, :f, :t, :a, 'x')"
                ),
                {
                    "id": f"lks_{uuid.uuid4().hex[:10]}",
                    "u": user_id,
                    "s": site["id"],
                    "j": job,
                    "f": ids[src],
                    "t": ids[dst],
                    "a": action,
                },
            )
    found = await run_checks(site, user_id, None)
    assert ids["/pricing"] not in found["orphan_pages"].context
    assert ids["/pricing"] not in found["unlinked_mentions"].context
    assert not found["site_skeleton"].work
    assert ids["/old"] not in found["link_cleanup"].context


async def test_merged_link_agents_join_their_parts(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])

    async def run(name):
        async with unit_of_work() as db:
            return await CHECKS[name](
                db,
                CheckContext(
                    user_id=user_id, site_id=site["id"], domain=site["domain"], since=None
                ),
            )

    assert (await run("key_page_links")).reason == "no_page_types"
    assert (await run("pages_need_links")).reason == "no_pages"

    ids = await seed_pages(site, user_id, typed=True)
    need = (await run("pages_need_links")).context
    assert "Pages nothing links to, or buried" in need and ids["/guides/one"] in need
    assert "Pages first seen in the last" in need and ids["/blog/new"] in need

    key = (await run("key_page_links")).context
    assert "Pages whose subject other passages may already name" in key
    assert "Money pages with few internal links" in key

    hygiene = (await run("link_hygiene")).context
    assert "home → " in hygiene
    assert "redirects to" not in hygiene and "is broken" not in hygiene


async def seed_cleanup_site(site, user_id: str) -> dict[str, str]:
    pages = {
        "/": ("money", "home", 200, 300),
        "/tools/seo-audit": ("money", "tool", 200, 300),
        "/signup": ("utility", "account", 200, 50),
        "/alternatives/a": ("informational", "comparison", 200, 700),
        "/alternatives/b": ("informational", "comparison", 200, 700),
        "/alternatives/c": ("informational", "comparison", 200, 700),
        "/alternatives/d": ("informational", "comparison", 200, 700),
        "/guides/dense": ("informational", "guide", 200, 300),
        "/gone": (None, None, 404, None),
        **{f"/blog/p{i}": ("informational", "article", 200, 500) for i in range(30)},
    }
    ids: dict[str, str] = {}
    async with unit_of_work() as db:
        for path, (page_type, broad, status, words) in pages.items():
            page_id = f"pg_{uuid.uuid4().hex[:10]}"
            ids[path] = page_id
            await db.execute(
                text(
                    "insert into site_pages (id, user_id, site_id, url, status, title, inlinks,"
                    " depth, word_count, created_at) values (:id, :u, :s, :url, :status, :title,"
                    " 3, 1, :words, now() - interval '40 days')"
                ),
                {
                    "id": page_id,
                    "u": user_id,
                    "s": site["id"],
                    "url": f"https://{site['domain']}{path}",
                    "status": status,
                    "title": path,
                    "words": words,
                },
            )
            if page_type:
                await db.execute(
                    text(
                        "insert into site_page_llm_extraction (id, user_id, site_id, page_id,"
                        " page_type, broad_page_type, confidence)"
                        " values (:id, :u, :s, :p, :t, :b, 0.9)"
                    ),
                    {
                        "id": f"ple_{uuid.uuid4().hex[:10]}",
                        "u": user_id,
                        "s": site["id"],
                        "p": page_id,
                        "t": page_type,
                        "b": broad,
                    },
                )

        async def link(src: str, dst: str, anchor: str, count: int = 1) -> None:
            await db.execute(
                text(
                    "insert into site_page_links (id, user_id, site_id, src_page_id, dst_page_id,"
                    " dst_url, region, anchor, count) values (:id, :u, :s, :src, :dst, :url,"
                    " 'body', :anchor, :count)"
                ),
                {
                    "id": f"spl_{uuid.uuid4().hex[:10]}",
                    "u": user_id,
                    "s": site["id"],
                    "src": ids[src],
                    "dst": ids[dst],
                    "url": f"https://{site['domain']}{dst}",
                    "anchor": anchor,
                    "count": count,
                },
            )

        comparisons = [p for p in pages if p.startswith("/alternatives/")]
        for page in comparisons:
            await link(page, "/tools/seo-audit", "Run the free SEO audit")
            await link(page, "/signup", "Start free")
            for other in comparisons:
                if other != page:
                    await link(page, other, f"Compare {other}")
        for i in range(14):
            await link("/alternatives/a", f"/blog/p{i}", f"Read about topic {i}")
        for i in range(25):
            await link("/guides/dense", f"/blog/p{i}", f"Topic {i}")
        await link("/blog/p1", "/blog/p2", "the second post", count=4)
        await link("/blog/p3", "/gone", "an old post")
    return ids


async def test_link_cleanup_skips_template_and_call_to_action_links(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    ids = await seed_cleanup_site(site, user_id)
    async with unit_of_work() as db:
        found = await checks.link_cleanup(
            db,
            CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=None),
        )
    assert found.work
    context = found.context
    crowded = context.split("far more links than its length supports")[1].split("\n\n")[0]
    assert ids["/guides/dense"] in crowded
    assert "25 links in about 300 words" in crowded
    assert "up to 13" in crowded
    assert ids["/alternatives/a"] not in crowded
    assert ids["/gone"] not in context and "is broken" not in context
    assert f"links to https://{site['domain']}/blog/p2 (page id {ids['/blog/p2']}) 4 times" in (
        context
    )
    assert "budget" not in context
