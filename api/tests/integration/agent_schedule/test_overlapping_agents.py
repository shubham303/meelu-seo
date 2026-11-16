import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from src.core.database import unit_of_work
from tests.integration.agent_schedule.test_agent_schedule import new_site, owner_of
from tests.integration.agent_schedule.test_new_agents import GUIDE, add_page, check


async def page_ids(site) -> dict[str, str]:
    async with unit_of_work() as db:
        found = await db.execute(
            text("select url, id from site_pages where site_id = :s"), {"s": site["id"]}
        )
        return {url.split(site["domain"])[1]: page_id for url, page_id in found.all()}


async def add_searches(site, user_id, query, pages, position=12.0):
    today = datetime.now(UTC).date()
    async with unit_of_work() as db:
        for i in range(10):
            for path in pages:
                await db.execute(
                    text(
                        "insert into site_search_daily (id, user_id, site_id, day, query, page,"
                        " device, country, clicks, impressions, position) values"
                        " (:id, :u, :s, :d, :q, :p, 'DESKTOP', 'usa', 1, 20, :pos)"
                    ),
                    {
                        "id": f"ssd_{uuid.uuid4().hex[:10]}",
                        "u": user_id,
                        "s": site["id"],
                        "d": today - timedelta(days=i),
                        "q": query,
                        "p": f"https://{site['domain']}{path}",
                        "pos": position,
                    },
                )


async def add_split_suggestion(site, user_id, keyword, paths, state="open"):
    async with unit_of_work() as db:
        await db.execute(
            text(
                "insert into seo_suggestions (id, user_id, site_id, kind, title, suggestion,"
                " evidence, urls, keyword, state, fingerprint) values (:id, :u, :s, 'fix_split',"
                " 't', 's', 'e', :urls, :k, :state, :f)"
            ),
            {
                "id": f"seo_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "urls": [f"https://{site['domain']}{p}" for p in paths],
                "k": keyword,
                "state": state,
                "f": uuid.uuid4().hex,
            },
        )


async def add_pillar(site, user_id, members, state="review_approved"):
    async with unit_of_work() as db:
        job = f"sj_{uuid.uuid4().hex[:10]}"
        await db.execute(
            text(
                "insert into structure_jobs (id, user_id, site_id, prompt) values (:id, :u, :s, 'p')"
            ),
            {"id": job, "u": user_id, "s": site["id"]},
        )
        await db.execute(
            text(
                "insert into pillar_page_suggestions (id, user_id, site_id, job_id, topic,"
                " member_page_ids, member_key, state, suggestion) values (:id, :u, :s, :j,"
                " 'descaling', :m, :k, :state, 'x')"
            ),
            {
                "id": f"pps_{uuid.uuid4().hex[:10]}",
                "u": user_id,
                "s": site["id"],
                "j": job,
                "m": members,
                "k": ",".join(sorted(members)),
                "state": state,
            },
        )


async def test_similar_pages_skips_pages_a_pillar_page_already_groups(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        await add_page(db, site, user_id, "/descale", [(GUIDE, 1)])
        await add_page(db, site, user_id, "/how-to-descale", [(GUIDE, 1)])
    assert (await check("similar_pages", site, user_id)).work
    ids = await page_ids(site)
    await add_pillar(site, user_id, [ids["/descale"], ids["/how-to-descale"]], state="draft")
    assert (await check("similar_pages", site, user_id)).work
    await add_pillar(site, user_id, [ids["/descale"], ids["/how-to-descale"], "pg_other"])
    assert not (await check("similar_pages", site, user_id)).work


async def test_split_searches_skip_pages_another_agent_already_paired(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    await add_searches(site, user_id, "descale kettle", ["/descale", "/how-to-descale"])
    found = await check("split_searches", site, user_id)
    assert found.work and "descale kettle" in found.context

    await add_split_suggestion(
        site, user_id, "kettle cleaning", ["/descale", "/how-to-descale"], state="rejected"
    )
    assert (await check("split_searches", site, user_id)).work

    await add_split_suggestion(site, user_id, "kettle cleaning", ["/how-to-descale", "/descale"])
    assert not (await check("split_searches", site, user_id)).work


async def test_pillar_pages_skip_searches_already_handled_as_a_split(client, email):
    site = await new_site(client, email)
    user_id = await owner_of(site["id"])
    async with unit_of_work() as db:
        for path in ("/a", "/b", "/c"):
            await add_page(db, site, user_id, path, [])
    await add_searches(site, user_id, "kettle care", ["/a", "/b", "/c"])
    found = await check("pillar_pages", site, user_id)
    assert '"kettle care"' in found.context

    await add_split_suggestion(site, user_id, "kettle care", ["/a", "/b"])
    found = await check("pillar_pages", site, user_id)
    assert '"kettle care"' not in found.context
