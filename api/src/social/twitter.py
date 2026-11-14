from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.connected_apps.catalog import SOCIAL, TWITTER, TWITTER_CREATE_POST, TWITTER_LOOKUP_POST
from src.connected_apps.schemas import ConnectedAppRecord
from src.connected_apps.service import connected_app_service
from src.social.schemas import Metrics
from src.social.shape import count, first_value

PUBLIC_METRICS = {
    "impression_count": "impressions",
    "like_count": "likes",
    "reply_count": "comments",
    "retweet_count": "reposts",
    "quote_count": "quotes",
    "bookmark_count": "bookmarks",
}


def post_url(tweet_id: str) -> str:
    return f"https://x.com/i/status/{tweet_id}"


async def account(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None
) -> ConnectedAppRecord:
    return await connected_app_service.account(
        db, user_id, site_id, SOCIAL.name, TWITTER, connection_id
    )


async def publish(
    db: AsyncSession, user_id: str, site_id: str, connection: ConnectedAppRecord, text: str
) -> str | None:
    result = await connected_app_service.run(
        db,
        user_id,
        site_id,
        SOCIAL.name,
        "write",
        TWITTER_CREATE_POST,
        {"text": text},
        connection.id,
    )
    tweet_id = first_value(result.data, ("id", "id_str"))
    return str(tweet_id) if tweet_id is not None else None


async def metrics(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None, tweet_id: str
) -> Metrics:
    result = await connected_app_service.run(
        db,
        user_id,
        site_id,
        SOCIAL.name,
        "read",
        TWITTER_LOOKUP_POST,
        {"id": tweet_id, "tweet_fields": ["public_metrics"]},
        connection_id,
    )
    public: Any = first_value(result.data, ("public_metrics",))
    if not isinstance(public, dict):
        raise ValueError("X returned the post without its metrics.")
    return Metrics(**{field: count(public.get(key)) for key, field in PUBLIC_METRICS.items()})
