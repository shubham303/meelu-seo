from sqlalchemy.ext.asyncio import AsyncSession

from src.connected_apps.catalog import (
    LINKEDIN,
    LINKEDIN_CREATE_POST,
    LINKEDIN_ME,
    LINKEDIN_REACTIONS,
    SOCIAL,
)
from src.connected_apps.schemas import ConnectedAppRecord
from src.connected_apps.service import connected_app_service
from src.social.schemas import Metrics
from src.social.shape import POST_URN, count, first_match, first_value

PERSON = "urn:li:person:"


def post_url(post_urn: str) -> str:
    return f"https://www.linkedin.com/feed/update/{post_urn}/"


async def account(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None
) -> ConnectedAppRecord:
    return await connected_app_service.account(
        db, user_id, site_id, SOCIAL.name, LINKEDIN, connection_id
    )


async def author(
    db: AsyncSession, user_id: str, site_id: str, connection: ConnectedAppRecord
) -> str:
    result = await connected_app_service.run(
        db, user_id, site_id, SOCIAL.name, "read", LINKEDIN_ME, {}, connection.id
    )
    found = first_value(result.data, ("author_id", "sub", "id"))
    if not isinstance(found, str) or not found:
        raise ValueError(
            "LinkedIn did not say which member is signed in; connect the account again."
        )
    return found if found.startswith("urn:li:") else f"{PERSON}{found}"


async def publish(
    db: AsyncSession,
    user_id: str,
    site_id: str,
    connection: ConnectedAppRecord,
    author_urn: str,
    text: str,
    visibility: str,
) -> str | None:
    result = await connected_app_service.run(
        db,
        user_id,
        site_id,
        SOCIAL.name,
        "write",
        LINKEDIN_CREATE_POST,
        {"author": author_urn, "commentary": text, "visibility": visibility},
        connection.id,
    )
    return first_match(result.data, POST_URN)


async def metrics(
    db: AsyncSession, user_id: str, site_id: str, connection_id: str | None, post_urn: str
) -> Metrics:
    result = await connected_app_service.run(
        db,
        user_id,
        site_id,
        SOCIAL.name,
        "read",
        LINKEDIN_REACTIONS,
        {"entity": post_urn, "count": 1},
        connection_id,
    )
    paging = first_value(result.data, ("paging",))
    total = count(paging.get("total")) if isinstance(paging, dict) else None
    if total is None:
        raise ValueError("LinkedIn returned the reactions without their total.")
    return Metrics(likes=total)
