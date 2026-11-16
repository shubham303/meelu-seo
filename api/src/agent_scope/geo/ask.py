from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.geo.setup import DESK, LOADED_DESKS, TABLES
from src.agent_scope.lib import AgentScope, desk_guides, desk_tables
from src.geo.tools import (
    geo_check_queries,
    geo_remove_queries,
    geo_save_queries,
    geo_set_question_page,
    suggest_geo_queries,
)
from src.site_pages.models.site_page import SitePage

ASK = AskDesk(
    title="GEO",
    pen="""You can **grow or trim the tracked questions**: geo_save_queries adds or edits them; geo_remove_queries only when the user asks. A variation you propose is a related question (the follow-up, the prerequisite, the comparison), never a rewording.

You can **start checks** with geo_check_queries. A check costs paid AI use. Checks run on the server and take a minute or two; read geo_check afterwards for the outcome.

When the user names a page a question should be judged on, **set it** with geo_set_question_page. Every later check judges that page next to the closest pages search finds, and the question's verdict is about it. Find the page's id in site_pages first.

You can also **write a note for later tasks** with save_note when the user states a standing rule.

A check never changes the site. Every page change is the owner's to make.""",
    extra=[
        "**The SEO desk is always loaded here.** Use its keyword, search suggestion and Search Console reads when the user wants questions grounded in search data.",
        "**When the form draft names a question, the user is looking at it.** Read its latest geo_check row by that id before you answer, and plan from it: which required points the best page misses and what the page should add to answer them.",
        "**Explain a verdict from its evidence.** Read the latest geo_check row for the question: the required points, which of them the page answers with its quoted evidence, what each AI answer covers and cites, and the page's position. Never re-judge a page from memory.",
        "**A low_rank page answers fully but is hard for AI search to find.** The levers are its SEO, submitting the site to Bing Webmaster Tools (with IndexNow) and Brave Search, since ChatGPT search leans on Bing and Claude on Brave, and a robots.txt that lets the AI search bots in.",
        "**AI answers change from run to run.** A citation is never guaranteed, even for a covered question.",
    ],
    elsewhere=[
        "Writing the missing page → **Content**.",
        "Trends across many checks → **Analytics**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=desk_tables(*TABLES, SitePage),
    guides=desk_guides("geo", "pages"),
    writes=[
        geo_save_queries,
        geo_remove_queries,
        geo_check_queries,
        geo_set_question_page,
        suggest_geo_queries,
    ],
    providers=["seo-data"],
    loaded_desks=LOADED_DESKS,
    limits={"maxTurns": 40},
    system_prompt=ask_prompt(ASK),
)
