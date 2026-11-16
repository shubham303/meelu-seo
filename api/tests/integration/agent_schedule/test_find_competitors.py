import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.lineup import CHECKS
from src.core.database import unit_of_work
from src.seo.site_seo.competitor_repository import site_competitors
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of


async def check(site, user_id):
    async with unit_of_work() as db:
        return await CHECKS["find_competitors"](
            db, CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=None)
        )


async def seed_searches(site, user_id):
    today = datetime.now(UTC).date()
    async with unit_of_work() as db:
        for i in range(5):
            for query, position in (("shop pricing", 3.0), ("invoice software", 6.0)):
                await db.execute(
                    text(
                        "insert into site_search_daily (id, user_id, site_id, day, query, page,"
                        " device, country, clicks, impressions, position) values"
                        " (:id, :u, :s, :d, :q, :p, 'DESKTOP', 'usa', 1, 30, :pos)"
                    ),
                    {
                        "id": f"ssd_{uuid.uuid4().hex[:10]}",
                        "u": user_id,
                        "s": site["id"],
                        "d": today - timedelta(days=i),
                        "q": query,
                        "p": f"https://{site['domain']}/",
                        "pos": position,
                    },
                )


async def test_find_competitors_needs_a_site_profile(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])

    result = await check(site, user_id)
    assert result.work is False
    assert result.reason == "no_site_profile"


async def test_find_competitors_lists_non_brand_searches_and_room_left(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        await db.execute(
            text("update site set summary = 'Invoicing software for freelancers' where id = :s"),
            {"s": site["id"]},
        )
        await site_competitors.add_many(db, user_id, site["id"], {"rival.com": 40})
    await seed_searches(site, user_id)

    result = await check(site, user_id)
    assert result.work is True
    assert "Invoicing software for freelancers" in result.context
    assert "rival.com" in result.context
    assert "add at most 9 more" in result.context
    assert '"invoice software"' in result.context
    assert '"shop pricing"' not in result.context


async def test_find_competitors_stops_at_ten(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        await db.execute(
            text("update site set summary = 'Invoicing software' where id = :s"), {"s": site["id"]}
        )
        await site_competitors.add_many(
            db, user_id, site["id"], {f"rival{i}.com": None for i in range(10)}
        )

    result = await check(site, user_id)
    assert result.work is False
    assert result.reason == "competitors_full"
