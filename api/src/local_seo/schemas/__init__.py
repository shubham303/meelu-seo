from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import Field, computed_field, field_validator, model_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel, short_title

ActionType = Literal["BOOK", "ORDER", "SHOP", "LEARN_MORE", "SIGN_UP", "CALL"]
SuggestionArea = Literal[
    "profile",
    "consistency",
    "categories",
    "services",
    "website",
    "reviews",
    "posts",
    "social",
    "hours",
    "photos",
    "other",
]
SuggestionKind = Literal["profile", "review", "post", "other"]
SuggestionState = Literal["open", "approved", "rejected", "done"]
SuggestionPriority = Literal["p0", "p1", "p2", "p3"]
ChangeSource = Literal["meelu", "outside"]

REPLY_MAX_CHARS = 4000
POST_MAX_CHARS = 1500
DESCRIPTION_MAX_CHARS = 750
MAX_URLS = 50
MAX_FACTS = 4
WRITE_REVIEW_URL = "https://search.google.com/local/writereview?placeid="
QrFormat = Literal["svg", "png"]


def _required(value: Any, field: str) -> str:
    cleaned = ("" if value is None else str(value)).strip()
    if not cleaned:
        raise ValueError(f"`{field}` cannot be blank.")
    return cleaned


def _optional(value: Any) -> str | None:
    cleaned = ("" if value is None else str(value)).strip()
    return cleaned or None


def _urls(value: Any) -> list[str]:
    cleaned = [u for u in dict.fromkeys(str(v).strip() for v in value or []) if u]
    if len(cleaned) > MAX_URLS:
        raise ValueError(f"At most {MAX_URLS} urls per suggestion.")
    return cleaned


class AvailableLocation(EntityModel):
    account_name: str
    location_name: str
    title: str
    address_text: str | None = None
    website_uri: str | None = None
    location_id: str | None = None


class LocationAdd(RequestModel):
    account_name: str = Field(pattern=r"^accounts/[^/]+$")
    location_name: str = Field(pattern=r"^locations/[^/]+$")
    connection_id: str | None = None


class LocationUpdate(RequestModel):
    auto_reply: bool | None = None

    def changes(self) -> dict[str, Any]:
        return {
            key: getattr(self, key)
            for key in self.model_fields_set
            if getattr(self, key) is not None
        }


class Location(EntityModel):
    id: str
    site_id: str
    connection_id: str | None
    account_name: str
    location_name: str
    title: str
    primary_category: str | None
    primary_category_id: str | None
    additional_categories: list[dict[str, Any]]
    phone: str | None
    additional_phones: list[str]
    website_uri: str | None
    address: dict[str, Any]
    address_text: str | None
    region_code: str | None
    language_code: str | None
    lat: float | None
    lng: float | None
    service_area: dict[str, Any]
    regular_hours: dict[str, Any]
    special_hours: dict[str, Any]
    description: str | None
    services: list[dict[str, Any]]
    open_status: str | None
    place_id: str | None
    maps_uri: str | None
    new_review_uri: str | None
    average_rating: float | None
    review_count: int | None
    synced_at: JsDateTime | None
    sync_error: str | None
    reviews_synced_at: JsDateTime | None
    metrics_synced_at: JsDateTime | None
    auto_reply: bool
    created_at: JsDateTime
    updated_at: JsDateTime

    @computed_field
    @property
    def review_link(self) -> str | None:
        if self.new_review_uri:
            return self.new_review_uri
        if self.place_id:
            return f"{WRITE_REVIEW_URL}{self.place_id}"
        return None


class ProfileUpdate(RequestModel):
    title: str | None = None
    phone: str | None = None
    additional_phones: list[str] | None = None
    website_uri: str | None = None
    description: str | None = Field(None, max_length=DESCRIPTION_MAX_CHARS)
    address: dict[str, Any] | None = None
    regular_hours: dict[str, Any] | None = None
    special_hours: dict[str, Any] | None = None
    service_area: dict[str, Any] | None = None
    primary_category_id: str | None = Field(None, pattern=r"^categories/.+")
    additional_category_ids: list[str] | None = None
    services: list[dict[str, Any]] | None = None

    @field_validator("title", "phone", "website_uri", "description", mode="before")
    @classmethod
    def _strip(cls, value: Any) -> str | None:
        return None if value is None else str(value).strip()

    @field_validator("additional_category_ids")
    @classmethod
    def _categories(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        bad = [c for c in value if not c.startswith("categories/")]
        if bad:
            raise ValueError(f"Category ids look like categories/gcid:...; got {', '.join(bad)}.")
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def _something(self) -> ProfileUpdate:
        if not any(getattr(self, f) is not None for f in self.model_fields_set):
            raise ValueError("Nothing to change. Send at least one profile field.")
        if self.title is not None and not self.title:
            raise ValueError("The business name cannot be blank.")
        return self

    def changes(self) -> dict[str, Any]:
        return {f: getattr(self, f) for f in self.model_fields_set if getattr(self, f) is not None}


class ProfileChange(EntityModel):
    id: str
    location_id: str
    field: str
    before: Any = None
    after: Any = None
    source: str
    changed_at: JsDateTime


class Review(EntityModel):
    id: str
    site_id: str
    location_id: str
    review_name: str
    rating: int | None
    text: str | None
    reviewer: str | None
    posted_at: JsDateTime | None
    edited_at: JsDateTime | None
    reply: str | None
    replied_at: JsDateTime | None
    reply_draft: str | None
    created_at: JsDateTime
    updated_at: JsDateTime


class ReviewFilters(RequestModel):
    location_id: str | None = None
    rating: int | None = Field(None, ge=1, le=5)
    replied: bool | None = None
    has_draft: bool | None = None
    search: str | None = None


class ReviewDraft(RequestModel):
    reply_draft: str | None = Field(None, max_length=REPLY_MAX_CHARS)

    @field_validator("reply_draft", mode="before")
    @classmethod
    def _clean(cls, value: Any) -> str | None:
        return _optional(value)


class ReviewReply(RequestModel):
    text: str = Field(min_length=1, max_length=REPLY_MAX_CHARS)

    @field_validator("text", mode="before")
    @classmethod
    def _clean(cls, value: Any) -> str:
        return _required(value, "text")


class DraftItem(RequestModel):
    review_id: str
    text: str = Field(min_length=1, max_length=REPLY_MAX_CHARS)


class MetricsDay(EntityModel):
    day: date
    impressions_desktop_maps: int | None
    impressions_desktop_search: int | None
    impressions_mobile_maps: int | None
    impressions_mobile_search: int | None
    calls: int | None
    directions: int | None
    website_clicks: int | None
    conversations: int | None
    bookings: int | None


class SearchTerm(EntityModel):
    month: date
    term: str
    impressions: int | None
    below_threshold: int | None


class PostCreate(RequestModel):
    summary: str = Field(min_length=1, max_length=POST_MAX_CHARS)
    action_type: ActionType | None = None
    action_url: str | None = None

    @field_validator("summary", mode="before")
    @classmethod
    def _clean(cls, value: Any) -> str:
        return _required(value, "summary")

    @field_validator("action_url", mode="before")
    @classmethod
    def _url(cls, value: Any) -> str | None:
        return _optional(value)

    @model_validator(mode="after")
    def _action(self) -> PostCreate:
        if self.action_url and not self.action_type:
            raise ValueError("A button link needs a button type.")
        if self.action_type and self.action_type != "CALL" and not self.action_url:
            raise ValueError(f"A {self.action_type} button needs a link.")
        if self.action_type == "CALL" and self.action_url:
            raise ValueError("A CALL button uses the profile's phone number; leave the link out.")
        return self


class Post(EntityModel):
    id: str
    site_id: str
    location_id: str
    post_name: str | None
    summary: str
    action_type: str | None
    action_url: str | None
    state: str | None
    search_url: str | None
    posted_at: JsDateTime
    created_at: JsDateTime


class Category(EntityModel):
    name: str
    display_name: str


class SyncResult(EntityModel):
    location: Location
    reviews: int
    metric_days: int
    search_terms: int
    changes: int
    errors: list[str]


class Deleted(EntityModel):
    id: str
    deleted: bool = True


class SuggestionFact(RequestModel):
    value: str
    label: str

    @field_validator("value", "label", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str:
        return _required(value, info.field_name)


class SuggestionCreate(RequestModel):
    kind: SuggestionKind = "other"
    area: SuggestionArea
    title: str
    suggestion: str
    evidence: str
    facts: list[SuggestionFact] = Field(default_factory=list, max_length=MAX_FACTS)
    location_id: str | None = None
    urls: list[str] = Field(default_factory=list)
    keyword: str | None = None
    priority: SuggestionPriority = "p2"

    @field_validator("title", "suggestion", "evidence", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str:
        return _required(value, info.field_name)

    @field_validator("keyword", "location_id", mode="before")
    @classmethod
    def _optional_text(cls, value: Any) -> str | None:
        return _optional(value)

    @field_validator("title")
    @classmethod
    def _short_title(cls, value: str | None) -> str | None:
        return short_title(value, "`suggestion` and `evidence`")

    @field_validator("urls", mode="before")
    @classmethod
    def _clean_urls(cls, value: Any) -> list[str]:
        return _urls(value)


class SuggestionUpdate(RequestModel):
    kind: SuggestionKind | None = None
    area: SuggestionArea | None = None
    title: str | None = None
    suggestion: str | None = None
    evidence: str | None = None
    facts: list[SuggestionFact] | None = Field(default=None, max_length=MAX_FACTS)
    urls: list[str] | None = None
    keyword: str | None = None
    priority: SuggestionPriority | None = None
    state: SuggestionState | None = None
    rejection_reason: str | None = None

    @field_validator("title", "suggestion", "evidence", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str | None:
        return None if value is None else _required(value, info.field_name)

    @field_validator("title")
    @classmethod
    def _short_title(cls, value: str | None) -> str | None:
        return short_title(value, "`suggestion` and `evidence`")

    @field_validator("keyword", "rejection_reason", mode="before")
    @classmethod
    def _optional_text(cls, value: Any) -> str | None:
        return _optional(value)

    @field_validator("urls", mode="before")
    @classmethod
    def _clean_urls(cls, value: Any) -> list[str] | None:
        return None if value is None else _urls(value)

    @model_validator(mode="after")
    def _something(self) -> SuggestionUpdate:
        if not self.model_fields_set:
            raise ValueError("Nothing to change.")
        return self

    def changes(self) -> dict[str, Any]:
        nullable = {"keyword", "rejection_reason"}
        values = {
            key: getattr(self, key)
            for key in self.model_fields_set
            if getattr(self, key) is not None or key in nullable
        }
        if self.facts is not None:
            values["facts"] = [fact.model_dump() for fact in self.facts]
        return values


class SuggestionFilters(RequestModel):
    state: SuggestionState | None = None
    kind: SuggestionKind | None = None
    area: SuggestionArea | None = None
    location_id: str | None = None
    search: str | None = None


class SuggestionFactRecord(EntityModel):
    value: str
    label: str


class Suggestion(EntityModel):
    id: str
    site_id: str
    location_id: str | None = None
    kind: str
    area: str
    title: str
    suggestion: str
    evidence: str
    facts: list[SuggestionFactRecord]
    urls: list[str]
    keyword: str | None = None
    priority: str
    state: str
    rejection_reason: str | None = None
    fingerprint: str
    created_at: JsDateTime
    updated_at: JsDateTime
