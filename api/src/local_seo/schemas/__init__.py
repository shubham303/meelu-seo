from datetime import date
from typing import Any

from pydantic import Field

from src.core.schemas import EntityModel, JsDateTime, RequestModel

GRID_SIZES = (5, 7, 9)
MIN_SPACING_M = 200
MAX_SPACING_M = 10000
SCHEDULES = ("off", "every_15_days", "monthly")
SCHEDULE_DAYS = {"every_15_days": 15, "monthly": 30}
IMPORTANCE = ("low", "medium", "high")
SCAN_TRIGGERS = ("user", "agent", "schedule")
SCAN_STATUSES = ("queued", "running", "done", "error", "stopped")
ISSUE_STATES = ("open", "dismissed", "resolved")
SEVERITIES = ("high", "medium", "low")
MADE_BY = ("owner", "google")
DEPTH = 20
MISS_RANK = DEPTH + 1
TOP_THREE = 3
DEFAULT_ZOOM = 15
MAX_KEYWORDS_PER_LOCATION = 50
MAX_KEYWORD_CHARS = 120
POINT_PRICE_USD = 0.0006
RUNNING_TIMEOUT_MINUTES = 40
SCAN_CONCURRENCY = 3
REVIEW_STALE_DAYS = 90
SPECIAL_HOURS_AHEAD_DAYS = 30


class LocationSync(RequestModel):
    gbp_name: str
    title: str
    place_id: str | None = None
    cid: str | None = None
    primary_category: str | None = None
    additional_categories: list[str] = Field(default_factory=list)
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    is_service_area: bool = False
    service_area: list[Any] = Field(default_factory=list)
    phone: str | None = None
    website_uri: str | None = None
    description: str | None = None
    hours: list[Any] = Field(default_factory=list)
    special_hours: list[Any] = Field(default_factory=list)
    attributes: list[Any] = Field(default_factory=list)
    services: list[Any] = Field(default_factory=list)
    profile_state: dict[str, Any] = Field(default_factory=dict)
    google_updated: list[str] = Field(default_factory=list)


class LocationsSyncRequest(RequestModel):
    locations: list[LocationSync]


class MetricRow(RequestModel):
    day: date
    impressions_desktop_maps: int = 0
    impressions_desktop_search: int = 0
    impressions_mobile_maps: int = 0
    impressions_mobile_search: int = 0
    calls: int = 0
    directions: int = 0
    website_clicks: int = 0
    messages: int = 0
    bookings: int = 0


class MetricsSyncRequest(RequestModel):
    rows: list[MetricRow]


class SearchTermRow(RequestModel):
    term: str
    impressions: int | None = None
    below_threshold: int | None = None


class SearchTermsSyncRequest(RequestModel):
    month: date
    rows: list[SearchTermRow]


class ReviewSync(RequestModel):
    gbp_review_id: str
    rating: int | None = None
    text: str | None = None
    reviewer: str | None = None
    posted_at: JsDateTime | None = None
    reply: str | None = None
    replied_at: JsDateTime | None = None


class ReviewsSyncRequest(RequestModel):
    reviews: list[ReviewSync]


class LocationPatchRequest(RequestModel):
    scan_center_lat: float | None = None
    scan_center_lng: float | None = None
    scan_grid: int | None = None
    scan_spacing_m: int | None = None
    scan_schedule: str | None = None

    def changes(self) -> dict[str, Any]:
        return self.model_dump(exclude_unset=True)


class KeywordUpsertItem(RequestModel):
    text: str
    enabled: bool = True
    importance: str | None = None
    importance_reason: str | None = None
    probe_rank: int | None = None
    probed: bool = False


class KeywordPatchRequest(RequestModel):
    enabled: bool | None = None
    importance: str | None = None
    importance_reason: str | None = None

    def changes(self) -> dict[str, Any]:
        return self.model_dump(exclude_unset=True)


class ScanStartRequest(RequestModel):
    location_id: str
    keyword_id: str | None = None
    keyword: str | None = None
    skip_cache: bool = False


class IssuePatchRequest(RequestModel):
    state: str


class ReviewPatchRequest(RequestModel):
    reply_draft: str | None = None


class ReplyDraftItem(RequestModel):
    review_id: str
    draft: str


class LocationResponse(EntityModel):
    id: str
    site_id: str
    gbp_name: str
    place_id: str | None = None
    cid: str | None = None
    title: str
    primary_category: str | None = None
    additional_categories: list[str] = Field(default_factory=list)
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    is_service_area: bool
    service_area: list[Any] = Field(default_factory=list)
    phone: str | None = None
    website_uri: str | None = None
    description: str | None = None
    hours: list[Any] = Field(default_factory=list)
    special_hours: list[Any] = Field(default_factory=list)
    attributes: list[Any] = Field(default_factory=list)
    services: list[Any] = Field(default_factory=list)
    profile_state: dict[str, Any] = Field(default_factory=dict)
    scan_center_lat: float | None = None
    scan_center_lng: float | None = None
    scan_grid: int
    scan_spacing_m: int
    scan_schedule: str
    synced_at: JsDateTime | None = None
    reviews_synced_at: JsDateTime | None = None
    created_at: JsDateTime
    updated_at: JsDateTime


class KeywordResponse(EntityModel):
    id: str
    location_id: str
    text: str
    enabled: bool
    importance: str | None = None
    importance_reason: str | None = None
    probe_rank: int | None = None
    probed_at: JsDateTime | None = None
    created_at: JsDateTime
    updated_at: JsDateTime


class ScanResponse(EntityModel):
    id: str
    location_id: str
    keyword_id: str | None = None
    keyword: str
    grid: int
    spacing_m: int
    center_lat: float
    center_lng: float
    zoom: int
    status: str
    progress: dict[str, Any] = Field(default_factory=dict)
    trigger: str
    skip_cache: bool
    from_cache: bool
    cost_micros: int
    arp: float | None = None
    atrp: float | None = None
    solv: float | None = None
    found_points: int | None = None
    own_ranks: list[int | None] = Field(default_factory=list)
    started_at: JsDateTime
    finished_at: JsDateTime | None = None
    error: str | None = None


class ScanResultResponse(EntityModel):
    row: int
    col: int
    lat: float
    lng: float
    rank: int
    place_id: str | None = None
    cid: str | None = None
    title: str
    category: str | None = None
    rating: float | None = None
    votes: int | None = None
    domain: str | None = None
    is_own: bool


class ScanDetailResponse(ScanResponse):
    results: list[ScanResultResponse] = Field(default_factory=list)


class ScanStartResponse(EntityModel):
    scan: ScanResponse
    estimated_cost_usd: float
    points: int


class KeywordWithScanResponse(KeywordResponse):
    latest_scan: ScanResponse | None = None


class IssueResponse(EntityModel):
    id: str
    location_id: str
    kind: str
    severity: str
    detail: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    state: str
    first_seen_at: JsDateTime
    resolved_at: JsDateTime | None = None


class ProfileChangeResponse(EntityModel):
    id: str
    location_id: str
    field: str
    before: Any = None
    after: Any = None
    made_by: str
    detected_at: JsDateTime
    seen_at: JsDateTime | None = None


class MetricDayResponse(EntityModel):
    day: date
    impressions_desktop_maps: int
    impressions_desktop_search: int
    impressions_mobile_maps: int
    impressions_mobile_search: int
    calls: int
    directions: int
    website_clicks: int
    messages: int
    bookings: int


class SearchTermResponse(EntityModel):
    id: str
    month: date
    term: str
    impressions: int | None = None
    below_threshold: int | None = None


class ReviewResponse(EntityModel):
    id: str
    location_id: str
    gbp_review_id: str
    rating: int | None = None
    text: str | None = None
    reviewer: str | None = None
    posted_at: JsDateTime | None = None
    reply: str | None = None
    replied_at: JsDateTime | None = None
    reply_draft: str | None = None
    sentiment: str | None = None
    topics: list[str] = Field(default_factory=list)


class CompetitorResponse(EntityModel):
    place_id: str | None = None
    cid: str | None = None
    title: str
    category: str | None = None
    rating: float | None = None
    votes: int | None = None
    domain: str | None = None
    points_seen: int
    points_above_you: int
    top_three_share: float
    average_rank: float
    keywords: list[str]


class SyncedCount(EntityModel):
    inserted: int
    updated: int


class LocationsSyncResponse(EntityModel):
    locations: list[LocationResponse]
    changes: int


class SyncStateLocation(EntityModel):
    id: str
    gbp_name: str
    last_metric_day: date | None = None
    last_search_term_month: date | None = None
    last_review_at: JsDateTime | None = None


class SummaryResponse(EntityModel):
    location_id: str
    keywords: int
    unscanned_keywords: int
    solv: float | None = None
    rating: float | None = None
    reviews: int
    unanswered_reviews: int
    negative_unanswered: int
    calls_recent: int | None = None
    calls_previous: int | None = None
    open_issues: int
    google_changes_unseen: int
    last_scan_at: JsDateTime | None = None
    top_competitor: CompetitorResponse | None = None


class DeleteResponse(EntityModel):
    id: str


class UpsertResponse(EntityModel):
    inserted: int
    updated: int
