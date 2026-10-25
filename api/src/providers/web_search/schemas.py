from datetime import date

from pydantic import Field, field_validator

from src.core.schemas import EntityModel, RequestModel

MAX_DOMAINS = 20


class WebSearchRequest(RequestModel):
    query: str = Field(min_length=1, max_length=400)
    allowed_domains: list[str] = Field(default_factory=list, max_length=MAX_DOMAINS)
    excluded_domains: list[str] = Field(default_factory=list, max_length=MAX_DOMAINS)
    after_date: date | None = None

    @field_validator("query")
    @classmethod
    def _query(cls, value: str) -> str:
        clean = " ".join(value.split())
        if not clean:
            raise ValueError("query is empty")
        return clean

    @field_validator("allowed_domains", "excluded_domains")
    @classmethod
    def _domains(cls, value: list[str]) -> list[str]:
        return sorted({d.strip().lower() for d in value if d.strip()})


class WebSearchResult(EntityModel):
    url: str
    title: str | None = None
    excerpt: str | None = None
    published_on: date | None = None


class WebSearchResponse(EntityModel):
    results: list[WebSearchResult]
