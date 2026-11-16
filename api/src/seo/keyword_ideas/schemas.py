from pydantic import Field, field_validator

from src.core.schemas import EntityModel, RequestModel
from src.seo.keyword_clusters.schemas import normalize_keyword

MAX_SEEDS = 5
MAX_IDEAS = 200


class KeywordIdeasRequest(RequestModel):
    seeds: list[str] = Field(min_length=1, max_length=MAX_SEEDS)
    limit: int = Field(50, ge=1, le=MAX_IDEAS)
    location_code: int | None = None

    @field_validator("seeds")
    @classmethod
    def _seeds(cls, value: list[str]) -> list[str]:
        cleaned = [k for k in dict.fromkeys(normalize_keyword(v) for v in value) if k]
        if not cleaned:
            raise ValueError("Pass at least one keyword.")
        return cleaned


class KeywordIdeas(EntityModel):
    seeds: list[str]
    keywords: list[str]
