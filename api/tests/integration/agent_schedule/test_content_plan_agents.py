import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.new_agents import content_plan_ideas, content_plan_searches
from src.core.database import unit_of_work
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of


async def add_search(db, site, user_id, query, position, impressions=30):
    for i in range(3):
        await db.execute(
            text(
                "insert into site_search_daily (id, user_id, site_id, day, query, page, device,"
                " country, clicks, impressions, position) values (:id, :u, :s, :d, :q, :p,"
                " 'DESKTOP', 'usa', 0, :imp, :pos)"
            ),
            {
                "id": f"ssd_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "d": date.today() - timedelta(days=i),
                "q": query,
                "p": f"https://{site['domain']}/",
                "imp": impressions,
                "pos": position,
            },
        )


async def add_plan(db, site, user_id, state="open"):
    await db.execute(
        text(
            "insert into seo_suggestions (id, user_id, site_id, kind, title, suggestion, evidence,"
            " fingerprint, state) values (:id, :u, :s, 'content_plan', 'Plan', 'pieces', 'why',"
            " :fp, :state)"
        ),
        {
            "id": f"sg_{uuid.uuid4().hex[:10]}",
            "u": user_id,
            "s": site["id"],
            "fp": uuid.uuid4().hex,
            "state": state,
        },
    )


async def test_search_plans_list_only_unanswered_non_brand_searches(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    ctx = CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=None)
    async with unit_of_work() as db:
        await add_search(db, site, user_id, "how to price handmade soap", 34.0)
        await add_search(db, site, user_id, "soap pricing tool", 4.0)
        await add_search(db, site, user_id, "shop reviews", 40.0)
        result = await content_plan_searches.check(db, ctx)
    assert result.work
    assert '"how to price handmade soap"' in result.context
    assert "soap pricing tool" not in result.context
    assert "shop reviews" not in result.context

    async with unit_of_work() as db:
        for _ in range(content_plan_searches.OPEN_PLANS_MAX):
            await add_plan(db, site, user_id)
        result = await content_plan_searches.check(db, ctx)
    assert not result.work and result.reason == "enough_suggested"

    later = CheckContext(
        user_id=user_id, site_id=site["id"], domain=site["domain"], since=datetime.now(UTC)
    )
    async with unit_of_work() as db:
        result = await content_plan_searches.check(db, later)
    assert not result.work


async def test_brainstorm_plans_wait_for_the_site_profile(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    ctx = CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=None)
    async with unit_of_work() as db:
        result = await content_plan_ideas.check(db, ctx)
    assert not result.work and result.reason == "no_site_profile"

    async with unit_of_work() as db:
        await db.execute(
            text("update site set summary = 'Handmade soap shop' where id = :s"), {"s": site["id"]}
        )
        await add_plan(db, site, user_id, state="user_rejected")
        result = await content_plan_ideas.check(db, ctx)
    assert result.work
    assert "Handmade soap shop" in result.context
    assert "user_rejected" in result.context
