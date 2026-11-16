import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.lineup import CHECKS
from src.core.database import unit_of_work
from src.seo.seo_suggestions.schemas import SuggestionCreateRequest
from src.seo.seo_suggestions.service import seo_suggestion_service
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of

SEARCHES = (
    ("how to descale a kettle", "/kettles", 10),
    ("how to descale a kettle", "/blog/limescale", 2),
    ("why does my kettle click", "/kettles", 4),
    ("what is limescale", "/blog/limescale", 6),
    ("which kettle boils fastest", "/kettles", 1),
    ("what is shop", "/", 30),
    ("electric kettle", "/kettles", 50),
    ("is tea healthy", "/blog/tea", 8),
)


async def check(site, user_id, since=None):
    async with unit_of_work() as db:
        return await CHECKS["question_gaps"](
            db,
            CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=since),
        )


async def seed(site, user_id):
    today = datetime.now(UTC).date()
    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into site_pages (id, user_id, site_id, url, status, title, h1)"
                " values (:id, :u, :s, :url, 200, 'Kettles', array['Our kettles'])"
            ),
            {
                "id": f"pg_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "url": f"https://{site['domain']}/kettles",
            },
        )
        for i in range(10):
            for query, path, impressions in SEARCHES:
                await db.execute(
                    text(
                        "insert into site_search_daily (id, user_id, site_id, day, query, page,"
                        " device, country, clicks, impressions, position) values"
                        " (:id, :u, :s, :d, :q, :p, 'DESKTOP', 'usa', :c, :i, 6.0)"
                    ),
                    {
                        "id": f"ssd_{uuid.uuid4().hex[:10]}",
                        "u": user_id,
                        "s": site["id"],
                        "d": today - timedelta(days=i),
                        "q": query,
                        "p": f"https://{site['domain']}{path}",
                        "c": 1 if i == 0 else 0,
                        "i": impressions,
                    },
                )
        await seo_suggestion_service.create(
            db,
            user_id,
            site["id"],
            SuggestionCreateRequest(
                kind="improve_page",
                title="Answer tea questions",
                suggestion="Add a section that answers: is tea healthy?",
                evidence="80 impressions",
                urls=[f"https://{site['domain']}/blog/tea"],
            ),
        )


async def test_question_gaps_needs_question_searches(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    result = await check(site, user_id)
    assert result.work is False
    assert result.reason == "no_question_searches"


async def test_question_gaps_groups_real_questions_by_page(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    await seed(site, user_id)

    result = await check(site, user_id)
    assert result.work is True
    context = result.context
    kettles = f"https://{site['domain']}/kettles (page id pg_"
    limescale = f"https://{site['domain']}/blog/limescale (not in the crawl)"
    assert kettles in context and "title: Kettles · H1: Our kettles" in context
    assert limescale in context
    assert context.index(kettles) < context.index(limescale)
    kettle_block = context[context.index(kettles) : context.index(limescale)]
    assert '"how to descale a kettle" · 120 impressions · 2 clicks' in kettle_block
    assert '"why does my kettle click" · 40 impressions' in kettle_block
    assert '"what is limescale" · 60 impressions' in context[context.index(limescale) :]
    assert "which kettle boils fastest" not in context
    assert "what is shop" not in context
    assert "electric kettle" not in context
    assert "is tea healthy" not in context

    later = await check(site, user_id, since=datetime.now(UTC) + timedelta(minutes=1))
    assert later.work is False
    assert later.reason == "nothing_new"
