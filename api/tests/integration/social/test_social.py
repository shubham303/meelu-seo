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
    "REDDIT_CREATE_REDDIT_POST": ["subreddit", "title", "text", "kind"],
    "REDDIT_RETRIEVE_POST_COMMENTS": ["article", "limit", "depth"],
    "REDDIT_GET_SUBREDDIT_RULES": ["subreddit"],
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
        elif slug == "REDDIT_CREATE_REDDIT_POST":
            data = {
                "json": {
                    "errors": [],
                    "data": {
                        "id": "1abcde",
                        "name": "t3_1abcde",
                        "url": "https://www.reddit.com/r/SEO/comments/1abcde/my_post/",
                    },
                }
            }
        elif slug == "REDDIT_RETRIEVE_POST_COMMENTS":
            data = {
                "post_listing": {
                    "data": {
                        "children": [
                            {"kind": "t3", "data": {"id": "1abcde", "score": 42, "num_comments": 5}}
                        ]
                    }
                },
                "comments_listing": {
                    "data": {"children": [{"kind": "t1", "data": {"score": 3, "body": "Nice"}}]}
                },
            }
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


async def test_social_accounts_list_twitter_linkedin_and_reddit(client, email, fake):
    await setup_site(client, email)
    r = await client.get(f"{BASE}/accounts")
    assert r.status_code == 200, r.text
    assert [a["app"] for a in r.json()["data"]] == ["twitter", "linkedin", "reddit"]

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


async def test_a_reddit_post_is_published_to_the_subreddit_and_tracked(client, email, fake):
    await setup_site(client, email)
    await connect(client, "reddit")

    r = await client.post(
        f"{BASE}/reddit/posts",
        json={"subreddit": "r/SEO", "title": "What we learned", "text": "Long story."},
    )
    assert r.status_code == 201, r.text
    post = r.json()["data"]
    assert post["redditId"] == "1abcde"
    assert post["subreddit"] == "SEO"
    assert post["url"] == "https://www.reddit.com/r/SEO/comments/1abcde/my_post/"
    assert fake.executed[-1] == (
        "REDDIT_CREATE_REDDIT_POST",
        {"subreddit": "SEO", "title": "What we learned", "text": "Long story.", "kind": "self"},
    )

    r = await client.post(f"{BASE}/reddit/posts/{post['id']}/refresh")
    assert r.status_code == 200, r.text
    refreshed = r.json()["data"]
    assert refreshed["score"] == 42
    assert refreshed["comments"] == 5
    assert fake.executed[-1] == (
        "REDDIT_RETRIEVE_POST_COMMENTS",
        {"article": "1abcde", "limit": 1, "depth": 1},
    )

    r = await client.get(f"{BASE}/reddit/posts")
    assert r.json()["pagination"]["total"] == 1


async def test_drafts_are_saved_edited_discarded_and_listed_by_state(client, email, fake):
    await setup_site(client, email)

    r = await client.post(
        f"{BASE}/drafts", json={"network": "twitter", "text": "Draft one https://example.com"}
    )
    assert r.status_code == 201, r.text
    first = r.json()["data"]
    assert first["state"] == "draft"
    assert first["createdBy"] == "user"
    assert first["links"] == ["https://example.com"]

    r = await client.post(
        f"{BASE}/drafts",
        json={"network": "reddit", "text": "Body", "subreddit": "/r/SEO/", "title": " Title "},
    )
    second = r.json()["data"]
    assert second["subreddit"] == "SEO"
    assert second["title"] == "Title"

    r = await client.patch(f"{BASE}/drafts/{first['id']}", json={"text": "Draft one, edited"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["text"] == "Draft one, edited"
    assert r.json()["data"]["links"] == []

    r = await client.patch(f"{BASE}/drafts/{second['id']}", json={"state": "discarded"})
    assert r.json()["data"]["state"] == "discarded"

    r = await client.get(f"{BASE}/drafts", params={"state": "draft"})
    assert [d["id"] for d in r.json()["data"]] == [first["id"]]
    r = await client.get(f"{BASE}/drafts")
    assert r.json()["pagination"]["total"] == 2

    r = await client.post(f"{BASE}/drafts/{second['id']}/post", json={})
    assert r.status_code == 409

    r = await client.delete(f"{BASE}/drafts/{first['id']}")
    assert r.status_code == 204
    r = await client.get(f"{BASE}/drafts/{first['id']}")
    assert r.status_code == 404


async def test_posting_a_draft_publishes_it_and_marks_it_posted(client, email, fake):
    await setup_site(client, email)

    r = await client.post(f"{BASE}/drafts", json={"network": "twitter", "text": "Ship day"})
    draft = r.json()["data"]
    r = await client.post(f"{BASE}/drafts/{draft['id']}/post", json={})
    assert r.status_code == 400
    assert "No active X (Twitter) connection" in r.text

    await connect(client, "twitter")
    r = await client.post(f"{BASE}/drafts/{draft['id']}/post", json={})
    assert r.status_code == 200, r.text
    posted = r.json()["data"]
    assert posted["state"] == "posted"
    assert posted["postUrl"] == "https://x.com/i/status/1850000000000000001"
    assert fake.executed[-1] == ("TWITTER_CREATION_OF_A_POST", {"text": "Ship day"})

    r = await client.post(f"{BASE}/drafts/{draft['id']}/post", json={})
    assert r.status_code == 409
    r = await client.patch(f"{BASE}/drafts/{draft['id']}", json={"text": "changed"})
    assert r.status_code == 409

    r = await client.get(f"{BASE}/twitter/posts")
    assert r.json()["pagination"]["total"] == 1


async def test_a_reddit_draft_needs_a_subreddit_and_title_to_post(client, email, fake):
    await setup_site(client, email)
    await connect(client, "reddit")
    r = await client.post(f"{BASE}/drafts", json={"network": "reddit", "text": "Body"})
    draft = r.json()["data"]
    r = await client.post(f"{BASE}/drafts/{draft['id']}/post", json={})
    assert r.status_code == 400
    assert "subreddit and a title" in r.text
