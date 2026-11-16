from typing import Literal

DESKS = (
    "seo",
    "technical-seo",
    "internal-links",
    "analytics",
    "backlinks",
    "geo",
    "local-seo",
    "social",
)
DeskName = Literal[
    "seo",
    "technical-seo",
    "internal-links",
    "analytics",
    "backlinks",
    "geo",
    "local-seo",
    "social",
]

RunStatus = Literal["queued", "running", "waiting", "done", "skipped", "failed", "stopped"]
RunEventKind = Literal["brief", "text", "tool", "result", "wrote", "note"]
QUEUED = "queued"
RUNNING = "running"
WAITING = "waiting"
SKIPPED = "skipped"
STOPPED = "stopped"
STOPPED_BY_USER = "You stopped this run."
ACTIVE_STATUSES = (QUEUED, RUNNING)
OPEN_STATUSES = (*ACTIVE_STATUSES, WAITING)

SEARCH_CONSOLE = "search_console"
ANALYTICS = "analytics"
BUSINESS_PROFILE = "business_profile"
SOCIAL = "social"
COMPETITORS = "competitors"
NEEDS = (SEARCH_CONSOLE, ANALYTICS, BUSINESS_PROFILE, SOCIAL, COMPETITORS)
CONNECTED_INPUTS = (SEARCH_CONSOLE, ANALYTICS, BUSINESS_PROFILE, SOCIAL)
PAGES = "pages"
PAGE_TYPES = "page_types"
SITE_PROFILE = "site_profile"
TRACKED_QUESTIONS = "tracked_questions"
PAGE_EMBEDDINGS = "page_embeddings"
KEY_EVENTS = "key_events"
DAILY_DATA = "daily_data"
HISTORY = "history"
COMPETITOR_BACKLINKS = "competitor_backlinks"
PLAN = "plan"
CREDITS = "credits"
SEARCH_INPUTS = (SEARCH_CONSOLE, DAILY_DATA, HISTORY)
TRAFFIC_INPUTS = (ANALYTICS, DAILY_DATA, KEY_EVENTS, HISTORY)
ACCOUNT_INPUTS = (PLAN, CREDITS)
HISTORY_DAYS = 56

DEFINITION_ID_PREFIX = "agdef"
SITE_DESK_ID_PREFIX = "sdesk"
RUN_ID_PREFIX = "arun"

NOTHING_NEW = "nothing_new"
SUBSCRIPTION = "subscription"
NO_CREDITS = "no_credits"
NO_PAGES = "no_pages"
NO_PAGE_TYPES = "no_page_types"
NO_SITE_PROFILE = "no_site_profile"
NO_TRACKED_QUESTIONS = "no_tracked_questions"
NO_PAGE_EMBEDDINGS = "no_page_embeddings"
NO_SIGNUP_EVENT = "no_signup_event"
NO_DAILY_DATA = "no_daily_data"
NOT_ENOUGH_HISTORY = "not_enough_history"
NO_COMPETITOR_BACKLINKS = "no_competitor_backlinks"
RUN_LIMIT_MAX = 100
STALE_RUN_MINUTES = 15
EVENT_LIMIT_MAX = 500
EVENT_CHARS = 4000
RUN_EVENTS_MAX = 1500
