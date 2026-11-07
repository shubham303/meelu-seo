from typing import Any

from pydantic import Field

from src.core.pagination import PaginationParams
from src.core.schemas import EntityModel, JsDateTime, RequestModel

VERSIONED_FIELDS = (
    "status",
    "content_hash",
    "title",
    "meta_description",
    "h1",
    "headings",
    "canonical",
    "robots_directives",
    "redirect_final",
    "schema_types",
    "word_count",
    "body_text",
    "static_body_text",
    "internal_link_urls",
)

CHANGE_NAMES = {
    "status": "status",
    "content_hash": "body",
    "title": "title",
    "meta_description": "meta_description",
    "h1": "h1",
    "headings": "headings",
    "canonical": "canonical",
    "robots_directives": "robots",
    "redirect_final": "redirect",
    "schema_types": "schema",
    "static_body_text": "static",
    "internal_link_urls": "links",
}

LIST_FIELDS = ("h1", "headings", "schema_types", "internal_link_urls")

FIRST_SEEN = "new"
RETURNED = "returned"
REMOVED = "removed"


class SitePageVersionFilters(RequestModel):
    page_id: str | None = None
    url: str | None = None
    changed_field: str | None = None
    since: JsDateTime | None = None
    until: JsDateTime | None = None


class SitePageVersionListQuery(SitePageVersionFilters):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    def filters(self) -> SitePageVersionFilters:
        return SitePageVersionFilters.model_validate(self.model_dump(exclude={"page", "page_size"}))

    def paging(self) -> PaginationParams:
        return PaginationParams(page=self.page, page_size=self.page_size).validate()


class SitePageVersionRecord(EntityModel):
    id: str
    site_id: str
    page_id: str | None
    url: str
    crawl_job_id: str | None
    captured_at: JsDateTime
    changed_fields: list[str]
    status: int | None
    content_hash: str | None
    title: str | None
    meta_description: str | None
    h1: list[str]
    headings: list[Any]
    canonical: str | None
    robots_directives: str | None
    redirect_final: str | None
    schema_types: list[str]
    word_count: int | None
    body_text: str | None
    static_body_text: str | None
    internal_link_urls: list[str]


class SitePageVersionResponse(SitePageVersionRecord):
    pass
