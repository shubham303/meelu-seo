from datetime import UTC, datetime
from typing import Any

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.credits.service import InsufficientCreditsError
from src.local_seo.repositories.reviews import local_reviews
from src.providers.errors import ProviderError
from src.providers.json_data_extractor.service import json_data_extractor
from src.providers.registry import Caller

log = get_logger()

SENTIMENTS = ("positive", "neutral", "negative")
BATCH = 25
MAX_TOPICS = 3

LABEL = """The data holds customer reviews of one local business, each with an id, a star rating and its text.
For each review, decide its sentiment (positive, neutral or negative) from the text and the rating together, and name up to three topics it is about. A topic is one or two plain lowercase words naming what the customer talks about, such as price, speed, staff, quality, booking, cleanliness, communication or parking. Reuse the same word for the same topic across reviews. Return every review id given."""

LABEL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "reviews": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "sentiment": {"type": "string", "enum": list(SENTIMENTS)},
                    "topics": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "sentiment", "topics"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["reviews"],
    "additionalProperties": False,
}


def clean_topics(raw: Any) -> list[str]:
    seen: dict[str, None] = {}
    for item in raw or []:
        topic = " ".join(str(item or "").lower().split())
        if topic:
            seen[topic] = None
    return list(seen)[:MAX_TOPICS]


class ReviewLabeller:
    async def run(self, user_id: str, site_id: str, location_id: str) -> None:
        caller = Caller(user_id=user_id, site_id=site_id)
        try:
            while await self._batch(caller, location_id):
                pass
        except (ProviderError, InsufficientCreditsError) as exc:
            log.info("local_seo.labels.stopped", location_id=location_id, error=str(exc))
        except Exception as exc:
            log.error("local_seo.labels.failed", location_id=location_id, error=str(exc))

    async def _batch(self, caller: Caller, location_id: str) -> bool:
        async with unit_of_work() as db:
            rows = await local_reviews.unlabelled(db, location_id, BATCH)
            data = [{"id": r.id, "rating": r.rating, "text": r.text} for r in rows]
        if not data:
            return False
        result = await json_data_extractor.extract(
            caller, {"local_seo": "review_labels"}, LABEL, {"reviews": data}, LABEL_SCHEMA
        )
        labels = {
            str(r.get("id")): r
            for r in (result.get("result") or {}).get("reviews") or []
            if isinstance(r, dict)
        }
        now = datetime.now(UTC)
        async with unit_of_work() as db:
            for item in data:
                row = await local_reviews.get(db, caller.site_id or "", item["id"])
                if row is None:
                    continue
                label = labels.get(item["id"]) or {}
                sentiment = label.get("sentiment")
                await local_reviews.update(
                    db,
                    row,
                    {
                        "sentiment": sentiment if sentiment in SENTIMENTS else None,
                        "topics": clean_topics(label.get("topics")),
                        "labelled_at": now,
                    },
                )
        return len(data) == BATCH


review_labeller = ReviewLabeller()
