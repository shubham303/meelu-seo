from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel

Platform = Literal["twitter", "linkedin"]
LinkedinVisibility = Literal["PUBLIC", "CONNECTIONS"]

TWITTER_MAX_CHARS = 25_000
LINKEDIN_MAX_CHARS = 3_000


def _text(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("The post needs some text.")
    return cleaned


class TwitterPostCreate(RequestModel):
    text: str = Field(min_length=1, max_length=TWITTER_MAX_CHARS)
    connection_id: str | None = None

    @field_validator("text")
    @classmethod
    def _clean(cls, value: str) -> str:
        return _text(value)


class LinkedinPostCreate(RequestModel):
    text: str = Field(min_length=1, max_length=LINKEDIN_MAX_CHARS)
    visibility: LinkedinVisibility = "PUBLIC"
    connection_id: str | None = None

    @field_validator("text")
    @classmethod
    def _clean(cls, value: str) -> str:
        return _text(value)


class Metrics(EntityModel):
    impressions: int | None = None
    likes: int | None = None
    comments: int | None = None
    reposts: int | None = None
    quotes: int | None = None
    bookmarks: int | None = None


class TwitterPost(EntityModel):
    id: str
    site_id: str
    connection_id: str | None
    account_label: str | None
    tweet_id: str | None
    text: str
    url: str | None
    links: list[str]
    posted_at: JsDateTime
    impressions: int | None
    likes: int | None
    comments: int | None
    reposts: int | None
    quotes: int | None
    bookmarks: int | None
    metrics_refreshed_at: JsDateTime | None
    metrics_error: str | None
    created_at: JsDateTime
    updated_at: JsDateTime


class LinkedinPost(EntityModel):
    id: str
    site_id: str
    connection_id: str | None
    account_label: str | None
    author_urn: str
    post_urn: str | None
    visibility: str
    text: str
    url: str | None
    links: list[str]
    posted_at: JsDateTime
    likes: int | None
    metrics_refreshed_at: JsDateTime | None
    metrics_error: str | None
    created_at: JsDateTime
    updated_at: JsDateTime


class MetricsRefreshed(EntityModel):
    platform: Platform
    refreshed: int
    failed: int


class SocialPostDeleted(EntityModel):
    id: str
    deleted: bool


class PublishedPost(EntityModel):
    external_id: str | None
    url: str | None
    author_urn: str | None = None
    posted_at: datetime
