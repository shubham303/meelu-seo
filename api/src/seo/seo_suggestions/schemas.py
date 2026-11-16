from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel, short_title
from src.seo.seo_suggestions.constants import (
    MAX_FACTS,
    MAX_URLS,
    NOTHING_TO_UPDATE,
    SuggestionKind,
    SuggestionPriority,
    SuggestionState,
)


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


class SuggestionFact(RequestModel):
    value: str
    label: str

    @field_validator("value", "label", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str:
        return _required(value, info.field_name)


class SuggestionCreateRequest(RequestModel):
    kind: SuggestionKind = "other"
    title: str
    suggestion: str
    evidence: str
    facts: list[SuggestionFact] = Field(default_factory=list, max_length=MAX_FACTS)
    urls: list[str] = Field(default_factory=list)
    keyword: str | None = None
    priority: SuggestionPriority = "p2"

    @field_validator("title", "suggestion", "evidence", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str:
        return _required(value, info.field_name)

    @field_validator("keyword", mode="before")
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


class SuggestionUpdateRequest(RequestModel):
    kind: SuggestionKind | None = None
    title: str | None = None
    suggestion: str | None = None
    evidence: str | None = None
    facts: list[SuggestionFact] | None = Field(default=None, max_length=MAX_FACTS)
    urls: list[str] | None = None
    keyword: str | None = None
    priority: SuggestionPriority | None = None
    state: SuggestionState | None = None
    rejection_reason: str | None = None
    ticket_url: str | None = None

    @field_validator("title", "suggestion", "evidence", mode="before")
    @classmethod
    def _text(cls, value: Any, info) -> str | None:
        return None if value is None else _required(value, info.field_name)

    @field_validator("title")
    @classmethod
    def _short_title(cls, value: str | None) -> str | None:
        return short_title(value, "`suggestion` and `evidence`")

    @field_validator("keyword", "rejection_reason", "ticket_url", mode="before")
    @classmethod
    def _optional_text(cls, value: Any) -> str | None:
        return _optional(value)

    @field_validator("urls", mode="before")
    @classmethod
    def _clean_urls(cls, value: Any) -> list[str] | None:
        return None if value is None else _urls(value)

    @model_validator(mode="after")
    def _something(self) -> SuggestionUpdateRequest:
        if not self.model_fields_set:
            raise ValueError(NOTHING_TO_UPDATE)
        return self

    def changes(self) -> dict[str, Any]:
        nullable = {"keyword", "rejection_reason", "ticket_url"}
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
    priority: SuggestionPriority | None = None
    kind: SuggestionKind | None = None
    search: str | None = None


class SuggestionFactRecord(EntityModel):
    value: str
    label: str


class SuggestionRecord(EntityModel):
    id: str
    site_id: str
    kind: str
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
    ticket_url: str | None = None
    created_at: JsDateTime
    updated_at: JsDateTime


class SuggestionDeleted(EntityModel):
    id: str
    deleted: bool = True
