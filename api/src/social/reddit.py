from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.connected_apps.catalog import REDDIT, REDDIT_CREATE_POST, REDDIT_POST_COMMENTS, SOCIAL
from src.connected_apps.schemas import ConnectedAppRecord
from src.connected_apps.service import connected_app_service
from src.social.schemas import Metrics
from src.social.shape import count, first_value, walk

FULLNAME_PREFIX = "t3_"


def post_url(reddit_id: str) -> str:
    return f"https://www.reddit.com/comments/{reddit_id}"


def bare_id(value: str) -> str:
    return value.removeprefix(FULLNAME_PREFIX)


async def account(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None
) -> ConnectedAppRecord:
    return await connected_app_service.account(
        db, user_id, site_id, SOCIAL.name, REDDIT, connection_id
    )


async def publish(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    connection: ConnectedAppRecord,
    subreddit: str,
    title: str,
    text: str,
) -> tuple[str | None, str | None]:
    result = await connected_app_service.run(
        db,
        user_id,
        site_id,
        SOCIAL.name,
        "write",
        REDDIT_CREATE_POST,
        {"subreddit": subreddit, "title": title, "text": text, "kind": "self"},
        connection.id,
    )
    found = first_value(result.data, ("id", "name"))
    reddit_id = bare_id(str(found)) if found is not None else None
    url = first_value(result.data, ("url",))
    if isinstance(url, str) and "reddit.com" in url:
        return reddit_id, url
    return reddit_id, post_url(reddit_id) if reddit_id else None


def _post_data(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict) and "num_comments" in value:
        return value
    return next((v for _, v in walk(value) if isinstance(v, dict) and "num_comments" in v), None)


async def metrics(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None, reddit_id: str
) -> Metrics:
    result = await connected_app_service.run(
        db,
        user_id,
        site_id,
        SOCIAL.name,
        "read",
        REDDIT_POST_COMMENTS,
        {"article": reddit_id, "limit": 1, "depth": 1},
        connection_id,
    )
    post = _post_data(result.data)
    if post is None:
        raise ValueError("Reddit returned the post without its score.")
    return Metrics(score=count(post.get("score")), comments=count(post.get("num_comments")))
