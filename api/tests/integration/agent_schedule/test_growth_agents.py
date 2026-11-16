import uuid
from datetime import UTC, date, datetime

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.new_agents import link_reclamation, map_pack_watch
from src.core.database import unit_of_work
from src.providers.errors import NoCreditsError
from src.providers.seo_data.service import seo_data
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of


def uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


async def context_for(site) -> CheckContext:
    return CheckContext(
        user_id=await owner_of(site["id"]),
        site_id=site["id"],
        domain=site["domain"],
        since=None,
    )


async def add_page(db, user_id, site, path, status, redirect_to=None):
    await db.execute(
        text(
            "insert into site_pages (id, user_id, site_id, url, status, redirect_to, title)"
            " values (:id, :u, :s, :url, :status, :redirect, 'Page')"
        ),
        {
            "id": uid("pg"),
            "u": user_id,
            "s": site["id"],
            "url": f"https://{site['domain']}{path}",
            "status": status,
            "redirect": redirect_to,
        },
    )


async def add_backlink(db, user_id, site, from_domain, to_path, rank=400):
    await db.execute(
        text(
            "insert into site_backlinks (id, user_id, site_id, site_domain, backlink_url,"
            " backlinking_domain, backlinking_url, anchor, domain_rank)"
            " values (:id, :u, :s, :d, :to, :fd, :from, 'great guide', :rank)"
        ),
        {
            "id": uid("bl"),
            "u": user_id,
            "s": site["id"],
            "d": site["domain"],
            "to": f"https://{site['domain']}{to_path}",
            "fd": from_domain,
            "from": f"https://{from_domain}/post",
            "rank": rank,
        },
    )


def lost_item(domain: str, rank: int = 500, spam: int = 2) -> dict:
    return {
        "domain_from": domain,
        "url_from": f"https://{domain}/review",
        "url_to": "https://example.com/pricing",
        "domain_from_rank": rank,
        "backlink_spam_score": spam,
        "page_from_external_links": 12,
        "attributes": [],
        "anchor": "pricing",
        "last_seen": "2026-11-01 10:00:00 +00:00",
    }


async def test_link_reclamation_lists_lost_links_and_links_to_dead_pages(
    client, email, monkeypatch
):
    site = await new_site(client, email)
    ctx = await context_for(site)
    async with unit_of_work() as db:
        await add_page(db, ctx.user_id, site, "/", 200)
        await add_page(db, ctx.user_id, site, "/old-guide", 404)
        await add_page(db, ctx.user_id, site, "/moved", 301, f"https://{site['domain']}/gone")
        await add_page(db, ctx.user_id, site, "/fine", 200)
        await add_backlink(db, ctx.user_id, site, "news.example", "/old-guide")
        await add_backlink(db, ctx.user_id, site, "blog.example", "/moved")
        await add_backlink(db, ctx.user_id, site, "happy.example", "/fine")

    calls = []

    async def lost_backlinks(caller, target, lost_after, limit):
        calls.append(target)
        return [
            lost_item("lost.example"),
            lost_item("spammy.example", spam=90),
            lost_item("happy.example"),
            lost_item("tiny.example", rank=5),
        ]

    monkeypatch.setattr(seo_data, "lost_backlinks", lost_backlinks)
    async with unit_of_work() as db:
        result = await link_reclamation.check(db, ctx)

    assert result.work
    assert calls == [site["domain"]]
    assert "lost.example" in result.context
    assert "spammy.example" not in result.context
    assert "tiny.example" not in result.context
    assert "happy.example" not in result.context
    assert "news.example" in result.context and "returns 404" in result.context
    assert "blog.example" in result.context and "which was not crawled" in result.context


async def test_link_reclamation_has_nothing_to_do_without_findings(client, email, monkeypatch):
    site = await new_site(client, email)
    ctx = await context_for(site)

    async def nothing(*args, **kwargs):
        return []

    monkeypatch.setattr(seo_data, "lost_backlinks", nothing)
    async with unit_of_work() as db:
        result = await link_reclamation.check(db, ctx)
    assert not result.work

    async def broke(*args, **kwargs):
        raise NoCreditsError("out")

    monkeypatch.setattr(seo_data, "lost_backlinks", broke)
    async with unit_of_work() as db:
        result = await link_reclamation.check(db, ctx)
    assert not result.work and result.reason == "nothing_new"

    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into site_backlink_prospects (id, user_id, site_id, domain)"
                " select :id, user_id, id, 'friend.example' from site where id = :s"
            ),
            {"id": uid("bp"), "s": site["id"]},
        )
        result = await link_reclamation.check(db, ctx)
    assert not result.work and result.reason == "no_credits"


async def add_location(db, user_id, site) -> str:
    location_id = uid("loc")
    await db.execute(
        text(
            "insert into local_locations (id, user_id, site_id, account_name, location_name,"
            " title, primary_category, place_id, lat, lng, language_code, average_rating,"
            " review_count, synced_at)"
            " values (:id, :u, :s, 'accounts/1', 'locations/1', 'Sunny Bakery', 'Bakery',"
            " 'place_me', 18.52, 73.85, 'en', 4.4, 31, :now)"
        ),
        {"id": location_id, "u": user_id, "s": site["id"], "now": datetime.now(UTC)},
    )
    for term, impressions in (("sunny bakery", 900), ("cake shop near me", 400), ("bakery", 300)):
        await db.execute(
            text(
                "insert into local_search_terms_monthly (id, user_id, site_id, location_id,"
                " month, term, impressions) values (:id, :u, :s, :loc, :m, :t, :i)"
            ),
            {
                "id": uid("lst"),
                "u": user_id,
                "s": site["id"],
                "loc": location_id,
                "m": date.today().replace(day=1),
                "t": term,
                "i": impressions,
            },
        )
    return location_id


async def test_map_pack_watch_compares_the_businesses_above(client, email, monkeypatch):
    site = await new_site(client, email)
    ctx = await context_for(site)
    async with unit_of_work() as db:
        location_id = await add_location(db, ctx.user_id, site)

    searched = []

    async def maps_results(caller, keyword, place, depth, refresh=False):
        searched.append((keyword, place["location_coordinate"]))
        return [
            {
                "type": "maps_search",
                "rank_group": 1,
                "title": "Cake Palace",
                "rating": {"value": 4.8, "votes_count": 420},
                "category": "Cake shop",
                "total_photos": 210,
                "domain": "cakepalace.example",
            },
            {
                "type": "maps_search",
                "rank_group": 2,
                "title": "Sunny Bakery",
                "place_id": "place_me",
                "rating": {"value": 4.4, "votes_count": 31},
                "category": "Bakery",
                "total_photos": 12,
            },
        ]

    monkeypatch.setattr(seo_data, "maps_results", maps_results)
    async with unit_of_work() as db:
        result = await map_pack_watch.check(db, ctx)

    assert result.work
    assert [k for k, _ in searched] == ["cake shop near me", "bakery"]
    assert searched[0][1] == "18.52,73.85,14z"
    assert f"Location id {location_id}" in result.context
    assert '"cake shop near me": this business shows at #2' in result.context
    assert "Cake Palace · 4.8 stars from 420 reviews" in result.context
    assert "photos: 210" in result.context


async def test_map_pack_watch_waits_for_a_business_profile(client, email):
    site = await new_site(client, email)
    ctx = await context_for(site)
    async with unit_of_work() as db:
        result = await map_pack_watch.check(db, ctx)
    assert not result.work
    assert result.reason == "needs_business_profile"
