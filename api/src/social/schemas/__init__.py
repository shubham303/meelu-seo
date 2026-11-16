from typing import Literal

from pydantic import Field, field_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel

Platform = Literal["twitter", "linkedin", "reddit"]
DraftState = Literal["draft", "posted", "discarded"]
DraftAuthor = Literal["user", "meelu", "agent"]
LinkedinVisibility = Literal["PUBLIC", "CONNECTIONS"]

TWITTER_MAX_CHARS = 25_000
LINKEDIN_MAX_CHARS = 3_000
REDDIT_MAX_CHARS = 40_000
REDDIT_TITLE_MAX_CHARS = 300
SUBREDDIT_MAX_CHARS = 21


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


def _subreddit(value: str) -> str:
    cleaned = value.strip().removeprefix("/").removeprefix("r/").strip("/")
    if not cleaned:
        raise ValueError("Pick the subreddit to post in.")
    return cleaned


class RedditPostCreate(RequestModel):
    subreddit: str = Field(min_length=1, max_length=SUBREDDIT_MAX_CHARS + 3)
    title: str = Field(min_length=1, max_length=REDDIT_TITLE_MAX_CHARS)
    text: str = Field(min_length=1, max_length=REDDIT_MAX_CHARS)
    connection_id: str | None = None

    @field_validator("subreddit")
    @classmethod
    def _clean_subreddit(cls, value: str) -> str:
        return _subreddit(value)

    @field_validator("title", "text")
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
    score: int | None = None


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


class RedditPost(EntityModel):
    id: str
    site_id: str
    connection_id: str | None
    account_label: str | None
    reddit_id: str | None
    subreddit: str
    title: str
    text: str
    url: str | None
    links: list[str]
    posted_at: JsDateTime
    score: int | None
    comments: int | None
    metrics_refreshed_at: JsDateTime | None
    metrics_error: str | None
    created_at: JsDateTime
    updated_at: JsDateTime


class SocialDraftCreate(RequestModel):
    network: Platform
    text: str = Field(min_length=1, max_length=TWITTER_MAX_CHARS)
    subreddit: str | None = Field(default=None, max_length=SUBREDDIT_MAX_CHARS + 3)
    title: str | None = Field(default=None, max_length=REDDIT_TITLE_MAX_CHARS)
    reason: str | None = None
    created_by: DraftAuthor = "user"

    @field_validator("text")
    @classmethod
    def _clean(cls, value: str) -> str:
        return _text(value)


class SocialDraftUpdate(RequestModel):
    network: Platform | None = None
    text: str | None = Field(default=None, min_length=1, max_length=TWITTER_MAX_CHARS)
    subreddit: str | None = Field(default=None, max_length=SUBREDDIT_MAX_CHARS + 3)
    title: str | None = Field(default=None, max_length=REDDIT_TITLE_MAX_CHARS)
    state: Literal["draft", "discarded"] | None = None

    @field_validator("text")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return None if value is None else _text(value)


class SocialDraftPost(RequestModel):
    visibility: LinkedinVisibility = "PUBLIC"
    connection_id: str | None = None


class SocialDraft(EntityModel):
    id: str
    site_id: str
    network: Platform
    text: str
    links: list[str]
    subreddit: str | None
    title: str | None
    reason: str | None
    created_by: str
    state: DraftState
    post_url: str | None
    created_at: JsDateTime
    updated_at: JsDateTime
