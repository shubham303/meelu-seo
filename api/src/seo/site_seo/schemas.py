from pydantic import Field, field_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel
from src.providers.seo_data.shape import own_domain
from src.seo.keyword_clusters.schemas import normalize_keyword
from src.seo.site_seo.constants import MAX_COMPARE_KEYWORDS, MAX_DOMAINS_PER_CALL


def clean_domains(values: list[str]) -> list[str]:
    cleaned = [d for d in dict.fromkeys(own_domain(v) for v in values) if d]
    if not cleaned:
        raise ValueError("Pass at least one domain.")
    return cleaned


class CompetitorRecord(EntityModel):
    id: str
    domain: str
    domain_rank: int | None = None
    created_at: JsDateTime


class DomainsRequest(RequestModel):
    domains: list[str] = Field(min_length=1, max_length=MAX_DOMAINS_PER_CALL)

    @field_validator("domains")
    @classmethod
    def _domains(cls, value: list[str]) -> list[str]:
        return clean_domains(value)


class CompetitorsChange(EntityModel):
    added: list[str] = Field(default_factory=list)
    removed: list[str] = Field(default_factory=list)
    unchanged: list[str] = Field(default_factory=list)
    competitors: list[str]


class CompareRequest(RequestModel):
    keywords: list[str] = Field(min_length=1, max_length=MAX_COMPARE_KEYWORDS)
    location_code: int | None = None

    @field_validator("keywords")
    @classmethod
    def _keywords(cls, value: list[str]) -> list[str]:
        cleaned = [k for k in dict.fromkeys(normalize_keyword(v) for v in value) if k]
        if not cleaned:
            raise ValueError("Pass at least one keyword.")
        return cleaned


class CompetitorRanking(EntityModel):
    keyword: str
    position: int
    url: str | None = None


class CompetitorComparison(EntityModel):
    keywords: list[str]
    rankings: dict[str, list[CompetitorRanking]]
    failed: list[str] = Field(default_factory=list)
