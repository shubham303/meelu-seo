from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.checks import CheckContext, CheckResult, lines, rows
from src.agent_schedule.constants import NO_SITE_PROFILE, SITE_PROFILE
from src.agent_schedule.definitions import SEO_WRITES, SeedDefinition
from src.agent_schedule.new_agents.content_plan_searches import (
    PLAN_RULES,
    known_plans,
    main_pages,
    plan_lines,
    too_many_open,
)
from src.agent_schedule.waiting.inputs import has_input

CHECK = "content_plan_ideas"
SEEDS_MAX = 15

PROMPT = f"""Your job: brainstorm what this website's customers search for and turn the best of it into content plans the owner can write.

Below is what the website sells, where it sells, its main pages, and the content plans already suggested. This job does not use the site's Search Console data; the keywords come from your own brainstorming.

Think like the site's customers: the problems they have before they buy, the questions they ask while comparing options, and what they need after buying. Write at most {SEEDS_MAX} short seed keywords that cover those moments and that the main pages do not already answer. Grow and cluster them with create_keyword_clusters_from_seeds, which drops noise and adds clickstream volume, then pick from the new clusters in seo_keyword_clusters with SQL.

{PLAN_RULES}"""


async def check(db: AsyncSession, ctx: CheckContext) -> CheckResult:
    if not await has_input(db, ctx.site_id, SITE_PROFILE):
        return CheckResult(work=False, reason=NO_SITE_PROFILE)
    plans = await known_plans(db, ctx.site_id)
    if too_many_open(plans):
        return CheckResult(work=False, reason="enough_suggested")
    site = (
        await rows(
            db,
            "select name, domain, summary, markets from site where id = :site",
            site=ctx.site_id,
        )
    )[0]
    return CheckResult(
        work=True,
        context="\n\n".join(
            [
                lines(
                    "The website:",
                    [
                        f"- {site['name']} ({site['domain']})",
                        f"- Markets: {', '.join(site['markets'] or []) or 'not set'}",
                        f"- What it sells: {(site['summary'] or '').strip()}",
                    ],
                ),
                lines("The site's main pages:", await main_pages(db, ctx.site_id)),
                lines("Content plans already suggested:", plan_lines(plans)),
            ]
        ),
    )


SEED = SeedDefinition(
    key="content-plan-ideas",
    desk="seo",
    desks=["seo"],
    name="Content plans from brainstorming",
    job="Topics your customers search for, brainstormed from what you sell and grouped into plans of pages to write",
    action="ask-seo",
    check=CHECK,
    every_days=30,
    prompt=PROMPT,
    writes=[*SEO_WRITES, "create_keyword_clusters_from_seeds"],
)
