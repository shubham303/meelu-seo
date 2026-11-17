import copy
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from src.agent.context import AgentContext, reset_context, set_context
from src.agent_schedule.checks import CheckContext
from src.agent_schedule.lineup import CHECKS
from src.connected_apps import composio
from src.connected_apps.service import connected_app_service
from src.core.database import unit_of_work
from src.local_seo.schemas import SuggestionFact
from src.local_seo.tools import save_local_suggestion
from src.settings import settings
from tests.conftest import signup

BASE = "/api/v1/local-seo"
ACCOUNT = "accounts/111"
LOCATION = "locations/222"
NAMES = {
    "categories/gcid:bakery": "Bakery",
    "categories/gcid:cafe": "Cafe",
    "categories/gcid:pastry_shop": "Pastry shop",
}
PROPERTIES = {
    "GOOGLE_BUSINESS_PROFILE_GET_ACCOUNTS": ["page_size", "cursor"],
    "GOOGLE_BUSINESS_PROFILE_LIST_LOCATIONS": ["account_name", "read_mask", "cursor"],
    "GOOGLE_BUSINESS_PROFILE_GET_LOCATION": ["location_name", "read_mask"],
    "GOOGLE_BUSINESS_PROFILE_GET_REVIEWS": ["location_name", "order_by", "page_size", "cursor"],
    "GOOGLE_BUSINESS_PROFILE_GET_DAILY_METRICS": [
        "location_name",
        "daily_metrics",
        "start_date",
        "end_date",
    ],
    "GOOGLE_BUSINESS_PROFILE_LIST_SEARCH_KEYWORD_IMPRESSIONS": [
        "location_name",
        "start_month",
        "end_month",
        "cursor",
    ],
    "GOOGLE_BUSINESS_PROFILE_GET_CATEGORIES": [
        "filter",
        "region_code",
        "language_code",
        "page_size",
    ],
    "GOOGLE_BUSINESS_PROFILE_UPDATE_LOCATION": ["location_name", "location", "update_mask"],
    "GOOGLE_BUSINESS_PROFILE_UPDATE_REVIEW_REPLY": ["review_name", "comment"],
    "GOOGLE_BUSINESS_PROFILE_DELETE_REVIEW_REPLY": ["review_name"],
    "GOOGLE_BUSINESS_PROFILE_CREATE_LOCAL_POST": [
        "location_name",
        "language_code",
        "topic_type",
        "summary",
        "call_to_action",
    ],
    "GOOGLE_BUSINESS_PROFILE_DELETE_LOCAL_POST": ["post_name"],
}


def google_location() -> dict:
    return {
        "name": LOCATION,
        "languageCode": "en",
        "title": "Northside Bakery",
        "phoneNumbers": {"primaryPhone": "+1 555-0100", "additionalPhones": []},
        "categories": {
            "primaryCategory": {"name": "categories/gcid:bakery", "displayName": "Bakery"},
            "additionalCategories": [{"name": "categories/gcid:cafe", "displayName": "Cafe"}],
        },
        "storefrontAddress": {
            "regionCode": "US",
            "postalCode": "97201",
            "administrativeArea": "OR",
            "locality": "Portland",
            "addressLines": ["12 Main St"],
        },
        "websiteUri": "https://example.com/",
        "regularHours": {
            "periods": [
                {
                    "openDay": "MONDAY",
                    "openTime": {"hours": 8},
                    "closeDay": "MONDAY",
                    "closeTime": {"hours": 17},
                }
            ]
        },
        "latlng": {"latitude": 45.5, "longitude": -122.6},
        "openInfo": {"status": "OPEN"},
        "metadata": {
            "placeId": "ChIJplace",
            "mapsUri": "https://maps.google.com/?cid=1",
            "newReviewUri": "https://search.google.com/local/writereview?placeid=ChIJplace",
        },
        "profile": {"description": "Fresh bread daily."},
        "serviceItems": [],
    }


def review(n: int, rating: str, replied: bool) -> dict:
    return {
        "name": f"{ACCOUNT}/{LOCATION}/reviews/r{n}",
        "reviewer": {"displayName": f"Guest {n}"},
        "starRating": rating,
        "comment": f"Review number {n}",
        "createTime": f"2026-10-0{n}T10:00:00Z",
        "updateTime": f"2026-10-0{n}T10:00:00Z",
        **(
            {"reviewReply": {"comment": "Thanks!", "updateTime": f"2026-10-0{n}T12:00:00Z"}}
            if replied
            else {}
        ),
    }


class FakeComposio:
    def __init__(self):
        self.prefix = uuid4().hex[:8]
        self.accounts: dict[str, dict] = {}
        self.executed: list[tuple[str, dict]] = []
        self.links = 0
        self.location = google_location()
        self.reviews = [review(2, "TWO", False), review(1, "FIVE", True)]

    async def auth_configs(self, toolkit):
        return [
            {
                "id": f"ac_{toolkit}",
                "status": "ENABLED",
                "auth_scheme": "OAUTH2",
                "is_composio_managed": False,
            }
        ]

    async def create_link(self, auth_config_id, user_id):
        self.links += 1
        account_id = f"ca_{self.prefix}_{self.links}"
        self.accounts[account_id] = {"id": account_id, "status": "ACTIVE", "alias": "Bakery"}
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
        short = slug.removeprefix("GOOGLE_BUSINESS_PROFILE_")
        if short == "GET_ACCOUNTS":
            data = {"accounts": [{"name": ACCOUNT, "accountName": "Bakery owner"}]}
        elif short == "LIST_LOCATIONS":
            data = {
                "locations": [
                    {
                        k: self.location[k]
                        for k in ("name", "title", "storefrontAddress", "websiteUri")
                    }
                ]
            }
        elif short == "GET_LOCATION":
            data = self.location
        elif short == "GET_REVIEWS":
            data = {"reviews": self.reviews, "averageRating": 3.5, "totalReviewCount": 2}
        elif short == "GET_DAILY_METRICS":
            data = {
                "multiDailyMetricTimeSeries": [
                    {
                        "dailyMetricTimeSeries": [
                            {
                                "dailyMetric": "CALL_CLICKS",
                                "timeSeries": {
                                    "datedValues": [
                                        {
                                            "date": {"year": 2026, "month": 11, "day": 1},
                                            "value": "4",
                                        },
                                        {"date": {"year": 2026, "month": 11, "day": 2}},
                                    ]
                                },
                            },
                            {
                                "dailyMetric": "WEBSITE_CLICKS",
                                "timeSeries": {
                                    "datedValues": [
                                        {
                                            "date": {"year": 2026, "month": 11, "day": 1},
                                            "value": "9",
                                        }
                                    ]
                                },
                            },
                        ]
                    }
                ]
            }
        elif short == "LIST_SEARCH_KEYWORD_IMPRESSIONS":
            data = {
                "searchKeywordsCounts": [
                    {"searchKeyword": "bakery near me", "insightsValue": {"value": "120"}},
                    {"searchKeyword": "sourdough portland", "insightsValue": {"threshold": "15"}},
                ]
            }
        elif short == "GET_CATEGORIES":
            data = {
                "categories": [
                    {"name": "categories/gcid:pastry_shop", "displayName": "Pastry shop"}
                ]
            }
        elif short == "UPDATE_LOCATION":
            for key, value in arguments["location"].items():
                self.location[key] = copy.deepcopy(value)
            cats = self.location["categories"]
            for c in [cats["primaryCategory"], *cats["additionalCategories"]]:
                c.setdefault("displayName", NAMES[c["name"]])
            data = self.location
        elif short == "UPDATE_REVIEW_REPLY":
            data = {"comment": arguments["comment"]}
        elif short == "DELETE_REVIEW_REPLY":
            data = {}
        elif short == "CREATE_LOCAL_POST":
            data = {
                "name": f"{ACCOUNT}/{LOCATION}/localPosts/p1",
                "state": "LIVE",
                "searchUrl": "https://local.google.com/place?post=p1",
            }
        elif short == "DELETE_LOCAL_POST":
            data = {}
        else:
            raise AssertionError(slug)
        return {"successful": True, "data": data}

    def calls(self, short: str) -> list[dict]:
        return [a for s, a in self.executed if s == f"GOOGLE_BUSINESS_PROFILE_{short}"]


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


async def connect(client):
    r = await client.post(
        "/api/v1/connected-apps", json={"desk": "local-seo", "app": "google_business_profile"}
    )
    assert r.status_code == 201, r.text


async def add_location(client) -> dict:
    r = await client.post(
        f"{BASE}/locations", json={"accountName": ACCOUNT, "locationName": LOCATION}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def test_accounts_list_only_business_profile_and_need_a_connection(client, email, fake):
    await setup_site(client, email)
    r = await client.get(f"{BASE}/accounts")
    assert r.status_code == 200, r.text
    assert [a["app"] for a in r.json()["data"]] == ["google_business_profile"]

    r = await client.get(f"{BASE}/available-locations")
    assert r.status_code == 400
    assert "No active Google Business Profile connection" in r.text


async def test_setup_reads_the_profile_and_syncs_reviews_metrics_and_search_terms(
    client, email, fake
):
    await setup_site(client, email)
    await connect(client)

    r = await client.get(f"{BASE}/available-locations")
    assert r.status_code == 200, r.text
    [available] = r.json()["data"]
    assert available["locationName"] == LOCATION
    assert available["accountName"] == ACCOUNT
    assert available["addressText"] == "12 Main St, Portland, OR, 97201, US"
    assert "locationId" not in available

    location = await add_location(client)
    assert location["title"] == "Northside Bakery"
    assert location["primaryCategory"] == "Bakery"
    assert location["additionalCategories"] == [
        {"name": "categories/gcid:cafe", "display_name": "Cafe"}
    ]
    assert location["phone"] == "+1 555-0100"
    assert location["description"] == "Fresh bread daily."
    assert location["reviewLink"].endswith("placeid=ChIJplace")

    r = await client.post(
        f"{BASE}/locations", json={"accountName": ACCOUNT, "locationName": LOCATION}
    )
    assert r.status_code == 409

    r = await client.post(f"{BASE}/locations/{location['id']}/sync")
    assert r.status_code == 200, r.text
    result = r.json()["data"]
    assert result["errors"] == []
    assert result["location"]["averageRating"] == 3.5
    assert result["location"]["reviewCount"] == 2
    assert fake.calls("GET_REVIEWS")[0]["location_name"] == f"{ACCOUNT}/{LOCATION}"

    r = await client.get(f"{BASE}/reviews", params={"replied": "false"})
    [unanswered] = r.json()["data"]
    assert unanswered["rating"] == 2
    assert unanswered["reviewer"] == "Guest 2"
    r = await client.get(f"{BASE}/reviews", params={"rating": 5})
    assert r.json()["data"][0]["reply"] == "Thanks!"

    r = await client.get(
        f"{BASE}/locations/{location['id']}/metrics",
        params={"start": "2026-11-01", "end": "2026-11-02"},
    )
    days = {d["day"]: d for d in r.json()["data"]}
    assert days["2026-11-01"]["calls"] == 4
    assert days["2026-11-01"]["websiteClicks"] == 9
    assert days["2026-11-02"]["calls"] == 0
    assert "directions" not in days["2026-11-01"]

    r = await client.get(f"{BASE}/locations/{location['id']}/search-terms")
    terms = r.json()["data"]
    assert {t["term"] for t in terms} >= {"bakery near me", "sourdough portland"}
    top = next(t for t in terms if t["term"] == "bakery near me")
    assert top["impressions"] == 120
    hidden = next(t for t in terms if t["term"] == "sourdough portland")
    assert hidden["belowThreshold"] == 15

    fake.location["phoneNumbers"] = {"primaryPhone": "+1 555-0199"}
    r = await client.post(f"{BASE}/locations/{location['id']}/sync")
    assert r.json()["data"]["changes"] == 1
    r = await client.get(f"{BASE}/locations/{location['id']}/changes")
    [change] = r.json()["data"]
    assert change["field"] == "phone"
    assert change["source"] == "outside"
    assert change["before"] == "+1 555-0100"
    assert change["after"] == "+1 555-0199"


async def test_profile_updates_send_only_the_changed_fields_and_are_logged(client, email, fake):
    await setup_site(client, email)
    await connect(client)
    location = await add_location(client)

    r = await client.get(
        f"{BASE}/locations/{location['id']}/categories", params={"query": "pastry"}
    )
    assert r.json()["data"] == [
        {"name": "categories/gcid:pastry_shop", "displayName": "Pastry shop"}
    ]
    assert fake.calls("GET_CATEGORIES")[0]["region_code"] == "US"

    r = await client.patch(f"{BASE}/locations/{location['id']}/profile", json={})
    assert r.status_code == 400

    r = await client.patch(
        f"{BASE}/locations/{location['id']}/profile",
        json={
            "description": "Fresh bread and pastries daily.",
            "additionalCategoryIds": ["categories/gcid:pastry_shop"],
        },
    )
    assert r.status_code == 200, r.text
    updated = r.json()["data"]
    assert updated["description"] == "Fresh bread and pastries daily."
    assert updated["additionalCategories"][0]["name"] == "categories/gcid:pastry_shop"
    [sent] = fake.calls("UPDATE_LOCATION")
    assert set(sent["update_mask"].split(",")) == {"profile.description", "categories"}
    assert sent["location"]["categories"]["primaryCategory"] == {"name": "categories/gcid:bakery"}

    r = await client.get(f"{BASE}/locations/{location['id']}/changes")
    fields = {c["field"]: c["source"] for c in r.json()["data"]}
    assert fields == {"description": "meelu", "additional_categories": "meelu"}


async def test_review_drafts_replies_and_reply_removal(client, email, fake):
    await setup_site(client, email)
    await connect(client)
    location = await add_location(client)
    await client.post(f"{BASE}/locations/{location['id']}/sync")
    r = await client.get(f"{BASE}/reviews", params={"replied": "false"})
    target = r.json()["data"][0]

    r = await client.patch(
        f"{BASE}/reviews/{target['id']}", json={"replyDraft": "  Sorry about that.  "}
    )
    assert r.json()["data"]["replyDraft"] == "Sorry about that."
    r = await client.get(f"{BASE}/reviews", params={"hasDraft": "true"})
    assert [d["id"] for d in r.json()["data"]] == [target["id"]]

    r = await client.put(f"{BASE}/reviews/{target['id']}/reply", json={"text": "  "})
    assert r.status_code == 400
    r = await client.put(
        f"{BASE}/reviews/{target['id']}/reply", json={"text": "Sorry, please call us."}
    )
    assert r.status_code == 200, r.text
    replied = r.json()["data"]
    assert replied["reply"] == "Sorry, please call us."
    assert "replyDraft" not in replied
    assert fake.calls("UPDATE_REVIEW_REPLY") == [
        {"review_name": target["reviewName"], "comment": "Sorry, please call us."}
    ]

    r = await client.delete(f"{BASE}/reviews/{target['id']}/reply")
    assert r.status_code == 200, r.text
    assert "reply" not in r.json()["data"]
    r = await client.get(f"{BASE}/reviews/nope")
    assert r.status_code == 404


async def test_profile_posts_are_published_recorded_and_deleted(client, email, fake):
    await setup_site(client, email)
    await connect(client)
    location = await add_location(client)

    r = await client.post(
        f"{BASE}/locations/{location['id']}/posts",
        json={"summary": "New sourdough", "actionType": "LEARN_MORE"},
    )
    assert r.status_code == 400
    r = await client.post(
        f"{BASE}/locations/{location['id']}/posts",
        json={
            "summary": "New sourdough every Friday.",
            "actionType": "LEARN_MORE",
            "actionUrl": "https://example.com/sourdough",
        },
    )
    assert r.status_code == 201, r.text
    post = r.json()["data"]
    assert post["postName"] == f"{ACCOUNT}/{LOCATION}/localPosts/p1"
    assert post["state"] == "LIVE"
    [sent] = fake.calls("CREATE_LOCAL_POST")
    assert sent["location_name"] == f"{ACCOUNT}/{LOCATION}"
    assert sent["call_to_action"] == {
        "action_type": "LEARN_MORE",
        "url": "https://example.com/sourdough",
    }

    r = await client.get(f"{BASE}/posts", params={"locationId": location["id"]})
    assert r.json()["pagination"]["total"] == 1
    r = await client.delete(f"{BASE}/posts/{post['id']}")
    assert r.status_code == 200, r.text
    assert fake.calls("DELETE_LOCAL_POST") == [{"post_name": post["postName"]}]
    r = await client.get(f"{BASE}/posts/{post['id']}")
    assert r.status_code == 404


async def test_review_qr_code_points_at_the_review_link(client, email, fake):
    await setup_site(client, email)
    await connect(client)
    location = await add_location(client)

    r = await client.get(f"{BASE}/locations/{location['id']}/review-qr")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/svg+xml")
    assert b"<svg" in r.content

    r = await client.get(
        f"{BASE}/locations/{location['id']}/review-qr", params={"format": "png", "download": "true"}
    )
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert "review-qr.png" in r.headers["content-disposition"]

    fake.location["metadata"] = {}
    await client.post(f"{BASE}/locations/{location['id']}/sync")
    r = await client.get(f"{BASE}/locations/{location['id']}/review-qr")
    assert r.status_code == 409


async def test_suggestions_crud_and_rejection_reason(client, email, fake):
    await setup_site(client, email)
    r = await client.post(
        f"{BASE}/suggestions",
        json={
            "area": "consistency",
            "title": "Phone differs",
            "suggestion": "Use one phone number on the site and the profile.",
            "evidence": "Profile +1 555-0100, contact page +1 555-0111.",
            "urls": ["https://example.com/contact", "https://example.com/contact"],
            "priority": "p1",
        },
    )
    assert r.status_code == 201, r.text
    created = r.json()["data"]
    assert created["urls"] == ["https://example.com/contact"]
    assert created["state"] == "open"
    assert created["kind"] == "other"
    assert created["facts"] == []

    r = await client.patch(f"{BASE}/suggestions/{created['id']}", json={"rejectionReason": "nope"})
    assert r.status_code == 400
    r = await client.patch(
        f"{BASE}/suggestions/{created['id']}",
        json={"state": "rejected", "rejectionReason": "The site number is right."},
    )
    assert r.json()["data"]["rejectionReason"] == "The site number is right."
    r = await client.get(f"{BASE}/suggestions", params={"state": "rejected", "area": "consistency"})
    assert r.json()["pagination"]["total"] == 1
    r = await client.delete(f"{BASE}/suggestions/{created['id']}")
    assert r.status_code == 200
    r = await client.get(f"{BASE}/suggestions/{created['id']}")
    assert r.status_code == 404


async def test_local_suggestions_refuse_duplicates_in_any_state(client, email, fake):
    await setup_site(client, email)
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    site_id = (await client.get("/api/v1/sites")).json()["data"][0]["id"]
    token = set_context(
        AgentContext(
            user_id=user_id,
            site_id=site_id,
            site_domain="example.com",
            role="",
            schema="",
            api_key="test",
        )
    )
    try:
        saved = await save_local_suggestion(
            kind="profile",
            area="hours",
            title="Add holiday hours",
            suggestion="Add your December holiday hours to the profile.",
            evidence="The site lists closures on Dec 24-26; the profile has no special hours.",
            facts=[SuggestionFact(value="3", label="closed days missing")],
        )
        assert saved.kind == "profile"
        assert [f.model_dump() for f in saved.facts] == [
            {"value": "3", "label": "closed days missing"}
        ]

        r = await client.patch(
            f"{BASE}/suggestions/{saved.id}", json={"state": "rejected", "rejectionReason": "No."}
        )
        assert r.status_code == 200

        with pytest.raises(HTTPException) as refused:
            await save_local_suggestion(
                kind="profile",
                area="hours",
                title="  add HOLIDAY hours ",
                suggestion="Again.",
                evidence="Same.",
            )
        assert refused.value.status_code == 409
        assert saved.id in refused.value.detail

        review = await save_local_suggestion(
            kind="review",
            area="reviews",
            title="Add holiday hours",
            suggestion="Different kind.",
            evidence="E.",
        )
        assert review.id != saved.id
    finally:
        reset_context(token)

    r = await client.get(f"{BASE}/suggestions", params={"kind": "review"})
    assert [row["id"] for row in r.json()["data"]] == [review.id]
    r = await client.post(
        f"{BASE}/suggestions",
        json={
            "kind": "review",
            "area": "reviews",
            "title": "add holiday hours",
            "suggestion": "S",
            "evidence": "E",
        },
    )
    assert r.status_code == 409


async def test_removing_a_location_keeps_the_google_profile(client, email, fake):
    await setup_site(client, email)
    await connect(client)
    location = await add_location(client)
    r = await client.delete(f"{BASE}/locations/{location['id']}")
    assert r.status_code == 200
    r = await client.get(f"{BASE}/locations")
    assert r.json()["data"] == []
    assert fake.calls("UPDATE_LOCATION") == []


async def review_replies_check(location: dict):
    async with unit_of_work() as db:
        user_id = (
            await db.execute(
                text("select user_id from site where id = :s"), {"s": location["siteId"]}
            )
        ).scalar_one()
        return await CHECKS["review_replies"](
            db,
            CheckContext(
                user_id=user_id, site_id=location["siteId"], domain="example.com", since=None
            ),
        )


async def test_auto_reply_is_off_by_default_and_switches_what_the_agent_may_post(
    client, email, fake
):
    await setup_site(client, email)
    await connect(client)
    location = await add_location(client)
    assert location["autoReply"] is False
    await client.post(f"{BASE}/locations/{location['id']}/sync")

    drafted = await review_replies_check(location)
    assert drafted.work
    assert drafted.limited_writes == {}
    assert "saved as drafts only" in drafted.context
    assert "reply_to_review" not in drafted.context

    r = await client.patch(f"{BASE}/locations/{location['id']}", json={"autoReply": True})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["autoReply"] is True
    r = await client.get(f"{BASE}/locations/{location['id']}")
    assert r.json()["data"]["autoReply"] is True

    posted = await review_replies_check(location)
    unanswered = await client.get(f"{BASE}/reviews", params={"replied": "false"})
    ids = frozenset(x["id"] for x in unanswered.json()["data"])
    assert posted.limited_writes == {"reply_to_review": ("review_id", ids)}
    assert "saved as drafts only" not in posted.context
    assert "reply_to_review" in posted.context

    r = await client.patch(f"{BASE}/locations/{location['id']}", json={"autoReply": False})
    assert r.json()["data"]["autoReply"] is False
    r = await client.patch(f"{BASE}/locations/{location['id']}", json={})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["autoReply"] is False
    r = await client.patch(f"{BASE}/locations/nope", json={"autoReply": True})
    assert r.status_code == 404


async def test_a_paragraph_local_title_is_refused(client, email, fake):
    await setup_site(client, email)
    body = {
        "area": "consistency",
        "suggestion": "Use one phone number on the site and the profile.",
        "evidence": "Profile +1 555-0100, contact page +1 555-0111.",
    }
    long_title = "The phone number on the profile does not match the contact page " * 2

    r = await client.post(f"{BASE}/suggestions", json={**body, "title": long_title})
    assert r.status_code == 400
    message = r.json()["error"]["message"]
    assert "90 or fewer" in message
    assert "`suggestion` and `evidence`" in message

    r = await client.post(f"{BASE}/suggestions", json={**body, "title": "Phone differs"})
    assert r.status_code == 201, r.text
    r = await client.patch(
        f"{BASE}/suggestions/{r.json()['data']['id']}", json={"title": long_title}
    )
    assert r.status_code == 400
    assert "90 or fewer" in r.json()["error"]["message"]
