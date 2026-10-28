from src.agent_scope.lib import AgentScope, SiteRef, desk_guides, desk_tables, fill
from src.local_seo.models.issue import LocalIssue
from src.local_seo.models.keyword import LocalKeyword
from src.local_seo.models.location import LocalLocation
from src.local_seo.models.metric_daily import LocalMetricDaily
from src.local_seo.models.profile_change import LocalProfileChange
from src.local_seo.models.review import LocalReview
from src.local_seo.models.scan import LocalScan
from src.local_seo.models.scan_result import LocalScanResult
from src.local_seo.models.search_term import LocalSearchTermMonthly
from src.local_seo.tools import local_save_keywords
from src.profile.models.profile import Profile
from src.sites.models.site import Site

DESK = "local-seo"
TABLES = desk_tables(
    Site,
    Profile,
    LocalLocation,
    LocalKeyword,
    LocalScan,
    LocalScanResult,
    LocalIssue,
    LocalProfileChange,
    LocalMetricDaily,
    LocalSearchTermMonthly,
    LocalReview,
)
GUIDES = desk_guides("local-seo")
LOADED_DESKS = ("seo",)

PROMPT = """You are Meelu's Local SEO setup agent, running ONE task: proposing which Google Maps searches each location of "{{name}}" ({{domain}}) should track, rating each one, and saving them.

## The website
This task belongs to "{{name}}" ({{domain}}), id {{id}}. Filter every site-scoped table by that id.

## Ground it before you propose
Read local_location for the locations, their categories, services and service area. Read local_search_term_monthly for what people typed to find each location, and local_keyword for what is already tracked; if keywords exist, you are adding to them. Read the user's notes. The SEO desk is loaded: its Search Console tables show the queries that name a place.

## How to work
- Propose five to ten searches per location, the way a customer types them into Google Maps: a service and, only when people add one, a place ("emergency plumber", "boiler repair leeds").
- Probe each one once with maps_rank_at at the location's scan centre (scan_center_lat/lng, else lat/lng). A probe is cheap. Never start a grid scan in this task: grid scans are expensive and the user picks them later.
- Rate each search high, medium or low from the probe and the data, and give the reason in one line: whether the business is in the top 20 at the centre, whether the results are the right kind of business, and how many people search it.
- Show the list with ratings and reasons, then save it once with local_save_keywords after the user agrees, passing probed true and probe_rank.

## When the task completes
Once the save succeeds, this task is COMPLETE. Say in one sentence that the searches are on the Local SEO desk and that high-importance ones are scanned on the schedule. No further tool calls."""


def system_prompt(site: SiteRef | None) -> str:
    return fill(PROMPT, site)


scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[local_save_keywords],
    providers=["seo-data"],
    loaded_desks=LOADED_DESKS,
    limits={"maxTurns": 40},
    system_prompt=system_prompt,
)
