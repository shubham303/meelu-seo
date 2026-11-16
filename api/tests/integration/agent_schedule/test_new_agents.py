import uuid

from sqlalchemy import text

from src.agent_schedule.checks import CheckContext
from src.agent_schedule.lineup import CHECKS
from src.core.database import unit_of_work
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of

DIMS = 384
GUIDE = (
    "To descale a kettle, fill it halfway with equal parts water and white vinegar, "
    "boil it, leave it for an hour, then rinse it three times with clean water before use. Repeat every month in hard water areas."
)
PRICES = (
    "Our kettles cost between twenty and sixty dollars, ship within two days, and come "
    "with a two year warranty that covers the element, the lid and the switch. Spare filters are sold separately in packs of two."
)


def vector(seed: int) -> str:
    values = [0.0] * DIMS
    values[seed % DIMS] = 1.0
    return "[" + ",".join(str(v) for v in values) + "]"


async def check(name, site, user_id, since=None):
    async with unit_of_work() as db:
        return await CHECKS[name](
            db,
            CheckContext(user_id=user_id, site_id=site["id"], domain=site["domain"], since=since),
        )


async def add_page(db, site, user_id, path, chunks):
    page_id = f"pg_{uuid.uuid4().hex[:10]}"
    await db.execute(
        text(
            "insert into site_pages (id, user_id, site_id, url, status, title)"
            " values (:id, :u, :s, :url, 200, :t)"
        ),
        {
            "id": page_id,
            "u": user_id,
            "s": site["id"],
            "url": f"https://{site['domain']}{path}",
            "t": path,
        },
    )
    for ordinal, (body, seed) in enumerate(chunks):
        await db.execute(
            text(
                "insert into site_chunks (id, user_id, site_id, page_id, ordinal, text, embedding)"
                " values (:id, :u, :s, :p, :o, :t, cast(:e as vector))"
            ),
            {
                "id": f"ch_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "p": page_id,
                "o": ordinal,
                "t": body,
                "e": vector(seed) if seed is not None else None,
            },
        )


async def test_similar_pages_waits_for_page_text_then_finds_the_pair(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        await add_page(db, site, user_id, "/descale", [(GUIDE, 1), (PRICES, None)])
    result = await check("similar_pages", site, user_id)
    assert result.reason == "no_page_embeddings"

    async with unit_of_work() as db:
        await db.execute(
            text(
                "update site_chunks set embedding = cast(:e as vector) where site_id = :s and embedding is null"
            ),
            {"e": vector(2), "s": site["id"]},
        )
        await add_page(db, site, user_id, "/how-to-descale", [(GUIDE, 1)])
        await add_page(db, site, user_id, "/shop", [(PRICES + " Free returns.", 3)])
    result = await check("similar_pages", site, user_id)
    assert result.work is True
    assert f"https://{site['domain']}/descale" in result.context
    assert f"https://{site['domain']}/how-to-descale" in result.context
    assert f"https://{site['domain']}/shop " not in result.context


async def test_question_ideas_lists_discarded_questions_and_stops_when_enough_wait(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    result = await check("question_ideas", site, user_id)
    assert result.reason == "no_site_profile"

    async with unit_of_work() as db:
        await db.execute(
            text("update site set summary = 'Kettles for tea lovers.' where id = :s"),
            {"s": site["id"]},
        )
        for i, state in enumerate(["tracked", "discarded"]):
            await db.execute(
                text(
                    "insert into geo_query (id, user_id, site_id, text, state)"
                    " values (:id, :u, :s, :t, :st)"
                ),
                {
                    "id": f"geq_{uuid.uuid4().hex[:10]}",
                    "u": user_id,
                    "s": site["id"],
                    "t": f"question {i}",
                    "st": state,
                },
            )
    result = await check("question_ideas", site, user_id)
    assert result.work is True
    discarded = result.context.index("Questions the owner discarded")
    assert "- question 1" in result.context[discarded:]
    assert "- question 0" in result.context[:discarded]
    assert "Suggest at most 10 new questions." in result.context

    async with unit_of_work() as db:
        for i in range(20):
            await db.execute(
                text(
                    "insert into geo_query (id, user_id, site_id, text, state)"
                    " values (:id, :u, :s, :t, 'suggested')"
                ),
                {
                    "id": f"geq_{uuid.uuid4().hex[:10]}",
                    "u": user_id,
                    "s": site["id"],
                    "t": f"waiting {i}",
                },
            )
    result = await check("question_ideas", site, user_id)
    assert result.reason == "enough_suggested"
