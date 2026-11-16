import src.agent.tools.core
import src.connected_apps.tools
import src.data_analytics.tools
import src.providers.seo_data.tools
import src.providers.web_search.tools
import src.seo.search_suggestions.tools
import src.seo.serp_history.tools
import src.seo.serp_results.tools
import src.social.tools  # noqa: F401
from src.agent import server
from src.agent_scope.analytics import ACTIONS as ANALYTICS_ACTIONS
from src.agent_scope.backlinks import ACTIONS as BACKLINKS_ACTIONS
from src.agent_scope.content import ACTIONS as CONTENT_ACTIONS
from src.agent_scope.geo import ACTIONS as GEO_ACTIONS
from src.agent_scope.internal_links import ACTIONS as INTERNAL_LINKS_ACTIONS
from src.agent_scope.lib import AgentScope
from src.agent_scope.local_seo import ACTIONS as LOCAL_SEO_ACTIONS
from src.agent_scope.overview import ACTIONS as OVERVIEW_ACTIONS
from src.agent_scope.profile import ACTIONS as PROFILE_ACTIONS
from src.agent_scope.seo import ACTIONS as SEO_ACTIONS
from src.agent_scope.social import ACTIONS as SOCIAL_ACTIONS
from src.agent_scope.technical_seo import ACTIONS as TECHNICAL_SEO_ACTIONS
from src.connected_apps.catalog import DESKS as CONNECTED_APP_DESKS
from src.notes.tools import delete_note, save_note, update_note
from src.subscription.plans import PLANS

WRITE_TOOLS = frozenset(server.WRITE_TOOLS)
WRITE_TOOL_NAMES = frozenset(t.__name__ for t in WRITE_TOOLS)

NOTE_TOOLS = (save_note, update_note, delete_note)

AGENT_SCOPES: dict[str, AgentScope] = {
    **OVERVIEW_ACTIONS,
    **SEO_ACTIONS,
    **BACKLINKS_ACTIONS,
    **TECHNICAL_SEO_ACTIONS,
    **INTERNAL_LINKS_ACTIONS,
    **CONTENT_ACTIONS,
    **PROFILE_ACTIONS,
    **ANALYTICS_ACTIONS,
    **GEO_ACTIONS,
    **SOCIAL_ACTIONS,
    **LOCAL_SEO_ACTIONS,
}


DESK_NAMES = frozenset(scope.desk for scope in AGENT_SCOPES.values())

DESK_BLURBS: dict[str, str] = {
    "profile": "The business profile record — who the user is, what they sell, voice and positioning; save or clear its fields.",
    "seo": "Keyword research and search competition — build keyword clusters (with intent and importance), read live and past Google results and search suggestions, track search volume, and curate competitors over Search Console and Analytics.",
    "backlinks": "Backlinks of this website, its competitors and any domain the user checks — fetch them, read backlink opportunities, dismiss or remove linking domains.",
    "technical-seo": "The technical audit — open issues, turn-downs, record, reject, restore or correct findings, fix briefs.",
    "internal-links": "Internal link and pillar page suggestions — run a link strategy through the generate, screen, review and rank pipeline.",
    "content": "Web pages written for the site — create and revise pieces with their title, H1, meta description, slug and target keyword.",
    "geo": "Questions people ask AI search — whether a page on the site answers each one, what ChatGPT, Claude and AI Overviews say and cite; add, remove and check tracked questions.",
    "social": "The user's own X, LinkedIn and Reddit posts published through Meelu — save draft posts, publish an approved post, refresh each post's engagement, and relate posts to Analytics visits.",
    "local-seo": "The user's own Google Business Profile — set up a location, sync and update the profile, read reviews and reply, publish profile posts, and save Local SEO suggestions from comparing the profile with the website, social handles and keyword research.",
    "analytics": "Analysis over this website's Search Console, Analytics and page data in the database — profiling, clustering, forecasting, period comparison, metric drivers; save findings as insights.",
    **{d.name: d.blurb for d in CONNECTED_APP_DESKS.values()},
}
LOADABLE_DESKS = frozenset(DESK_BLURBS)


def desk_addition(desk_name: str) -> AgentScope:
    scopes = [s for s in AGENT_SCOPES.values() if s.desk == desk_name]
    tagged_writes = [
        fn
        for fn in sorted(server.WRITE_TOOLS, key=lambda f: f.__name__)
        if server.TOOL_DESKS.get(fn) == desk_name
    ]
    writes = list(dict.fromkeys([w for s in scopes for w in s.writes] + tagged_writes))
    tables = list(dict.fromkeys(t for s in scopes if s.tables for t in s.tables))
    guides = tuple(dict.fromkeys(g for s in scopes for g in s.guides))
    local_tools = list(dict.fromkeys(t for s in scopes for t in s.local_tools))
    silent = list(dict.fromkeys(w for s in scopes for w in s.silent_writes))
    return AgentScope(
        desk=desk_name,
        system_prompt=lambda site: "",
        tables=tuple(tables),
        guides=guides,
        writes=writes,
        local_tools=local_tools,
        silent_writes=silent,
    )


def _attach_note_tools() -> None:
    for scope in AGENT_SCOPES.values():
        if scope.is_global:
            continue
        scope.writes = [w for w in scope.writes if w not in NOTE_TOOLS] + list(NOTE_TOOLS)


def _verify() -> None:
    planned = {desk for p in PLANS for desk in p.desks}
    unplanned = sorted((DESK_NAMES | LOADABLE_DESKS) - planned)
    if unplanned:
        raise RuntimeError(f"Desks no plan includes: {', '.join(unplanned)}.")
    for action, scope in AGENT_SCOPES.items():
        for tool in scope.writes:
            if tool not in WRITE_TOOLS:
                raise RuntimeError(f"{action}: {tool.__name__} is not a registered write tool.")
        creates = scope.create_tool if isinstance(scope.create_tool, list) else [scope.create_tool]
        for tool in creates:
            if tool is not None and tool not in scope.writes:
                raise RuntimeError(f"{action}: create_tool {tool.__name__} is not in its writes.")


_attach_note_tools()
_verify()
