from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.seo.keyword_clusters.schemas import normalize_keyword
from src.seo.keyword_ideas.schemas import KeywordIdeas, KeywordIdeasRequest


class KeywordIdeasService:
    async def find(self, caller: Caller, body: KeywordIdeasRequest, market: dict) -> KeywordIdeas:
        found = await seo_data.discover_keywords(caller, body.seeds, body.limit, market)
        seeds = set(body.seeds)
        keywords = [
            k for k in dict.fromkeys(normalize_keyword(f) for f in found) if k and k not in seeds
        ]
        return KeywordIdeas(seeds=body.seeds, keywords=keywords[: body.limit])


keyword_ideas_service = KeywordIdeasService()
