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

RunStatus = Literal["queued", "running", "done", "skipped", "failed"]
RunEventKind = Literal["brief", "text", "tool", "result", "wrote", "note"]
ACTIVE_STATUSES = ("queued", "running")

SEARCH_CONSOLE = "search_console"
ANALYTICS = "analytics"
BUSINESS_PROFILE = "business_profile"
SOCIAL = "social"
COMPETITORS = "competitors"
NEEDS = (SEARCH_CONSOLE, ANALYTICS, BUSINESS_PROFILE, SOCIAL, COMPETITORS)

DEFINITION_ID_PREFIX = "agdef"
SITE_DESK_ID_PREFIX = "sdesk"
RUN_ID_PREFIX = "arun"

NOTHING_NEW = "nothing_new"
SUBSCRIPTION = "subscription"
NO_CREDITS = "no_credits"
RUN_LIMIT_MAX = 100
STALE_RUN_MINUTES = 15
EVENT_LIMIT_MAX = 500
EVENT_CHARS = 4000
RUN_EVENTS_MAX = 1500
