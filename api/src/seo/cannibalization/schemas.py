from typing import Literal

from src.core.schemas import EntityModel


class CompetingPage(EntityModel):
    page: str
    page_id: str | None = None
    title: str | None = None
    clicks: int
    impressions: int
    position: float | None
    click_share: float | None
    impression_share: float


class CannibalizedQuery(EntityModel):
    query: str
    clicks: int
    impressions: int
    position: float | None
    split: float
    score: float
    pages: list[CompetingPage]


class CannibalizedQueryRollup(EntityModel):
    total: int
    rows: list[CannibalizedQuery]


class CannibalizedQueriesResponse(EntityModel):
    has_data: bool
    last_day: str | None = None
    days: int
    total: int
    rows: list[CannibalizedQuery]


class IndexablePage(EntityModel):
    id: str
    url: str
    title: str | None
    h1: list[str]
    canonical: str | None
    content_hash: str | None
    word_count: int | None
    inlinks: int


class DuplicatePage(EntityModel):
    page_id: str
    url: str
    title: str | None = None
    h1: str | None = None
    word_count: int | None = None
    inlinks: int
    canonical: Literal["self", "none"]
    index_state: str | None = None
    google_canonical: str | None = None


class DuplicatePair(EntityModel):
    kind: Literal["exact", "near"]
    similarity: float
    title_similarity: float
    same_h1: bool
    a: DuplicatePage
    b: DuplicatePage


class NearDuplicatesResponse(EntityModel):
    pages_checked: int
    pages_embedded: int
    threshold: float
    total: int
    rows: list[DuplicatePair]
