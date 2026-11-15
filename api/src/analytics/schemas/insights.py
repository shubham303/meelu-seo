from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import Field, field_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel, short_title

InsightKind = Literal["win", "drop", "pattern", "trend", "check"]
InsightArea = Literal["traffic", "search", "signups", "social", "content", "ai"]
InsightConfidence = Literal["high", "moderate"]
InsightState = Literal["new", "seen", "useful", "not_useful"]

MAX_FACTS = 4
CHAT_AGENT_KEY = "chat"
CONFIDENCE_REFUSED = (
    "Only findings with high or moderate confidence are saved as insights. Leave this one out."
)


def _required(value: Any, field: str) -> str:
    cleaned = ("" if value is None else str(value)).strip()
    if not cleaned:
        raise ValueError(f"`{field}` cannot be blank.")
    return cleaned


def _optional(value: Any) -> str | None:
    cleaned = ("" if value is None else str(value)).strip()
    return cleaned or None


class InsightFact(RequestModel):
    value: str
    label: str

    @field_validator("value", "label", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str:
        return _required(value, info.field_name)


class InsightCreateRequest(RequestModel):
    agent_key: str = CHAT_AGENT_KEY
    kind: InsightKind
    area: InsightArea
    title: str
    body: str
    how: str
    confidence: InsightConfidence
    metric: str
    period: str
    event: str | None = None
    event_date: date | None = None
    facts: list[InsightFact] = Field(default_factory=list, max_length=MAX_FACTS)
    suggestion_ref: str | None = None

    @field_validator("agent_key", "title", "body", "how", "metric", "period", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str:
        return _required(value, info.field_name)

    @field_validator("event", "suggestion_ref", mode="before")
    @classmethod
    def _optional_text(cls, value: Any) -> str | None:
        return _optional(value)

    @field_validator("title")
    @classmethod
    def _short_title(cls, value: str | None) -> str | None:
        return short_title(value, "`body`")

    @field_validator("confidence", mode="before")
    @classmethod
    def _confidence(cls, value: Any) -> str:
        cleaned = ("" if value is None else str(value)).strip().lower()
        if cleaned not in ("high", "moderate"):
            raise ValueError(CONFIDENCE_REFUSED)
        return cleaned


class InsightUpdateRequest(RequestModel):
    state: InsightState


class InsightFilters(RequestModel):
    area: InsightArea | None = None
    kind: InsightKind | None = None
    state: InsightState | None = None


class InsightFactRecord(EntityModel):
    value: str
    label: str


class InsightRecord(EntityModel):
    id: str
    site_id: str
    agent_key: str
    kind: str
    area: str
    title: str
    body: str
    how: str
    confidence: str
    metric: str
    period: str
    event: str | None = None
    event_date: date | None = None
    facts: list[InsightFactRecord]
    fingerprint: str
    state: str
    suggestion_ref: str | None = None
    created_at: JsDateTime
    updated_at: JsDateTime


class InsightSaved(EntityModel):
    saved: bool
    message: str
    insight: InsightRecord


class InsightDeleted(EntityModel):
    id: str
    deleted: bool = True
