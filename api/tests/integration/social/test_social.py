from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text

from src.connected_apps import composio
from src.connected_apps.service import connected_app_service
from src.core.database import unit_of_work
from src.settings import settings
from tests.conftest import signup

BASE = "/api/v1/social"
PROPERTIES = {
    "TWITTER_CREATION_OF_A_POST": ["text"],
    "TWITTER_POST_LOOKUP_BY_POST_ID": ["id", "tweet_fields"],
    "TWITTER_USER_LOOKUP_ME": [],
    "LINKEDIN_CREATE_LINKED_IN_POST": ["author", "commentary", "visibility", "lifecycleState"],
    "LINKEDIN_GET_MY_INFO": [],
    "LINKEDIN_LIST_REACTIONS": ["entity", "count"],
}


class FakeComposio:
    def __init__(self):
        self.prefix = uuid4().hex[:8]
        self.accounts: dict[str, dict] = {}
        self.executed: list[tuple[str, dict]] = []
        self.links = 0
        self.likes = 7

    async def auth_configs(self, toolkit):
        return [{"id": f"ac_{toolkit}", "status": "ENABLED", "is_composio_managed": True}]

    async def create_link(self, auth_config_id, user_id):
        self.links += 1
        account_id = f"ca_{self.prefix}_{self.links}"
        self.accounts[account_id] = {"id": account_id, "status": "ACTIVE", "alias": "@meelu"}
        return {"redirect_url": "https://connect", "connected_account_id": account_id}

    async def connected_accounts(self, account_ids):
        return [self.accounts[a] for a in account_ids if a in self.accounts]

    async def delete_account(self, account_id):
        self.accounts.pop(account_id, None)

    async def tools(self, slugs):
        return [
            {
                "slug": s,
                "input_parameters": {
                    "type": "object",
                    "properties": {p: {"type": "string"} for p in PROPERTIES[s]},
                },
            }
            for s in slugs
        ]

    async def execute(self, slug, user_id, account_id, arguments):
        self.executed.append((slug, arguments))
        if slug == "TWITTER_CREATION_OF_A_POST":
            data = {"data": {"id": "1850000000000000001", "text": arguments["text"]}}
        elif slug == "TWITTER_POST_LOOKUP_BY_POST_ID":
            data = {
                "data": {
                    "id": arguments["id"],
                    "public_metrics": {
                        "impression_count": 1200,
                        "like_count": self.likes,
                        "reply_count": 2,
                        "retweet_count": 3,
                        "quote_count": 1,
                        "bookmark_count": 4,
                    },
                }
            }
        elif slug == "LINKEDIN_GET_MY_INFO":
            data = {"response_dict": {"author_id": "abc123", "name": "Meelu"}}
        elif slug == "LINKEDIN_LIST_REACTIONS":
            data = {"elements": [{"reactionType": "LIKE"}], "paging": {"start": 0, "total": 11}}
        elif slug == "LINKEDIN_CREATE_LINKED_IN_POST":
            data = {"response_headers": {"x-restli-id": "urn:li:share:7300000000000000000"}}
        else:
            raise AssertionError(slug)
        return {"successful": True, "data": data}


@pytest.fixture
def fake(monkeypatch):
    fake = FakeComposio()
    for name in (
        "auth_configs",
        "create_link",
        "connected_accounts",
        "delete_account",
        "tools",
        "execute",
    ):
        monkeypatch.setattr(composio, name, getattr(fake, name))
    monkeypatch.setattr(settings, "composio_api_key", "test-key")
    connected_app_service._auth_configs.clear()
    connected_app_service._schemas.clear()
    return fake


async def setup_site(client, email):
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "example.com", "name": "Example"}
    )
    assert r.status_code == 201, r.text


async def connect(client, app):
    r = await client.post("/api/v1/connected-apps", json={"desk": "social", "app": app})
    assert r.status_code == 201, r.text


async def age_metrics(table: str, post_id: str) -> None:
    async with unit_of_work() as db:
        await db.execute(
            text(f"UPDATE {table} SET metrics_refreshed_at = :t WHERE id = :id"),
            {"t": datetime.now(UTC) - timedelta(hours=1), "id": post_id},
        )


async def test_social_accounts_list_only_twitter_and_linkedin(client, email, fake):
    await setup_site(client, email)
    r = await client.get(f"{BASE}/accounts")
    assert r.status_code == 200, r.text
    assert [a["app"] for a in r.json()["data"]] == ["twitter", "linkedin"]

    r = await client.post(f"{BASE}/twitter/posts", json={"text": "hello"})
    assert r.status_code == 400
    assert "No active X (Twitter) connection" in r.text


async def test_a_tweet_is_published_recorded_and_its_metrics_refreshed(client, email, fake):
    await setup_site(client, email)
    await connect(client, "twitter")

    r = await client.post(
        f"{BASE}/twitter/posts", json={"text": "  New guide: https://example.com/guide.  "}
    )
    assert r.status_code == 201, r.text
    post = r.json()["data"]
    assert post["tweetId"] == "1850000000000000001"
    assert post["text"] == "New guide: https://example.com/guide."
    assert post["links"] == ["https://example.com/guide"]
    assert post["url"] == "https://x.com/i/status/1850000000000000001"
    assert post["accountLabel"] == "@meelu"
    assert "likes" not in post
    assert fake.executed[0] == (
        "TWITTER_CREATION_OF_A_POST",
        {"text": "New guide: https://example.com/guide."},
    )

    r = await client.get(f"{BASE}/twitter/posts/{post['id']}")
    assert r.status_code == 200, r.text
    r = await client.get(f"{BASE}/twitter/posts/{post['id']}")
    refreshed = r.json()["data"]
    assert refreshed["impressions"] == 1200
    assert refreshed["likes"] == 7
    assert refreshed["comments"] == 2
    assert refreshed["reposts"] == 3
    assert refreshed["quotes"] == 1
    assert refreshed["bookmarks"] == 4

    fake.likes = 9
    r = await client.get(f"{BASE}/twitter/posts")
    assert r.json()["data"][0]["likes"] == 7
    await age_metrics("social_twitter_posts", post["id"])
    await client.get(f"{BASE}/twitter/posts")
    r = await client.get(f"{BASE}/twitter/posts")
    assert r.json()["data"][0]["likes"] == 9
    assert r.json()["pagination"]["total"] == 1

    r = await client.delete(f"{BASE}/twitter/posts/{post['id']}")
    assert r.status_code == 204
    r = await client.get(f"{BASE}/twitter/posts/{post['id']}")
    assert r.status_code == 404


async def test_a_linkedin_post_is_published_as_the_member_and_tracked(client, email, fake):
    await setup_site(client, email)
    await connect(client, "linkedin")

    r = await client.post(
        f"{BASE}/linkedin/posts", json={"text": "We shipped it.", "visibility": "CONNECTIONS"}
    )
    assert r.status_code == 201, r.text
    post = r.json()["data"]
    assert post["authorUrn"] == "urn:li:person:abc123"
    assert post["postUrn"] == "urn:li:share:7300000000000000000"
    assert post["visibility"] == "CONNECTIONS"
    assert fake.executed[-1] == (
        "LINKEDIN_CREATE_LINKED_IN_POST",
        {
            "author": "urn:li:person:abc123",
            "commentary": "We shipped it.",
            "visibility": "CONNECTIONS",
            "lifecycleState": "PUBLISHED",
        },
    )

    r = await client.post(f"{BASE}/linkedin/posts/{post['id']}/refresh")
    assert r.status_code == 200, r.text
    refreshed = r.json()["data"]
    assert refreshed["likes"] == 11
    assert "metricsError" not in refreshed
    assert fake.executed[-1] == (
        "LINKEDIN_LIST_REACTIONS",
        {"entity": "urn:li:share:7300000000000000000", "count": 1},
    )
