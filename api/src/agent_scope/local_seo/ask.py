from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.lib import AgentScope
from src.agent_scope.local_seo.setup import DESK, GUIDES, LOADED_DESKS, TABLES
from src.local_seo.tools import (
    local_remove_keywords,
    local_save_keywords,
    local_save_reply_drafts,
    local_start_scan,
)

ASK = AskDesk(
    title="Local SEO",
    produces="an answer about where a location shows on Google Maps, who ranks above it and why, and what to change on its Business Profile or site",
    pen="""You can **grow or trim the tracked searches** with local_save_keywords; local_remove_keywords only when the user asks. Probe a new search with maps_rank_at before you rate it.

You can **start a grid scan** with local_start_scan, one keyword per call. **Grid scans are expensive.** Scan only the keywords the user named, or propose the two or three that matter most with their cost (about $0.03 for a 7 by 7 grid) and wait for a yes. Never scan every tracked keyword. A scan returns at once and runs in the background for about 5 minutes: tell the user, carry on with other work, and read local_scan and local_scan_result for the outcome. Results are cached 15 days; pass skip_cache only when the user asks for fresh data.

You can **save reply drafts** to reviews with local_save_reply_drafts. The user edits and posts each reply in Google; Meelu never posts.

You can also **write a note for later tasks** with save_note when the user states a standing rule.

Meelu never edits the Business Profile, posts updates or photos, asks for reviews or reports other listings. Every change is the owner's to make; you give the exact value to change.""",
    extra=[
        "**The SEO desk is always loaded here.** Use it for the site's pages, Search Console queries that name a place, and backlinks.",
        "**Explain a rank from the data.** Read local_scan_result for the businesses above the location at the points in question, then business_profile for their categories, services, hours and reviews. Compare with local_location. Never guess a competitor's profile from memory.",
        "**Needs a look is deterministic.** local_issue rows come from fixed checks on every profile sync. Explain and prioritise them; do not re-run them.",
        "**No myths.** Geotagged photos, keywords in review replies, post counts and keywords added to the business name do not help, and the last can get a profile suspended.",
    ],
    elsewhere=[
        "Writing a service or area page → **Content**.",
        "Trends across many scans or metrics → **Analytics**.",
        "Whether AI search answers cite the business → **GEO**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[local_save_keywords, local_remove_keywords, local_start_scan, local_save_reply_drafts],
    providers=["seo-data"],
    loaded_desks=LOADED_DESKS,
    limits={"maxTurns": 50},
    system_prompt=ask_prompt(ASK),
)
