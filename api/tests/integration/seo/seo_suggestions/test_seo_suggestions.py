import pytest
from fastapi import HTTPException

from src.agent.context import AgentContext, reset_context, set_context
from src.seo.seo_suggestions.tools import (
    delete_seo_suggestion,
    save_seo_suggestion,
    update_seo_suggestion,
)
from tests.conftest import signup

URL = "/api/v1/site/seo/suggestions"


async def setup_site(client, email):
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "example.com", "name": "Example"}
    )
    assert r.status_code == 201, r.text
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    return user_id, r.json()["data"]["id"]


async def create(client, title, **extra):
    body = {
        "title": title,
        "suggestion": "Make one pillar page for the query.",
        "evidence": "Three pages split 4,100 impressions in Search Console.",
        **extra,
    }
    r = await client.post(URL, json=body)
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def test_suggestions_lifecycle(client, email):
    await setup_site(client, email)

    r = await client.post(URL, json={"title": "No evidence", "suggestion": "Do it."})
    assert r.status_code == 400

    r = await client.post(
        URL,
        json={"title": "T", "suggestion": "S", "evidence": "E", "priority": "urgent"},
    )
    assert r.status_code == 400

    r = await client.post(
        URL, json={"title": "T", "suggestion": "S", "evidence": "E", "kind": "rewrite"}
    )
    assert r.status_code == 400

    plain = await create(client, "Retitle the pricing page", priority="p1", kind="title")
    assert plain["state"] == "open"
    assert plain["priority"] == "p1"
    assert plain["kind"] == "title"
    assert plain["urls"] == []
    assert plain["facts"] == []
    assert len(plain["fingerprint"]) == 64
    assert "reportId" not in plain

    linked = await create(
        client,
        "Pillar page for espresso machines",
        kind="fix_split",
        urls=["https://example.com/a", "https://example.com/b", "https://example.com/a"],
        keyword="espresso machine",
        facts=[{"value": "4,100", "label": "impressions split"}, {"value": "3", "label": "pages"}],
    )
    assert linked["urls"] == ["https://example.com/a", "https://example.com/b"]
    assert linked["facts"] == [
        {"value": "4,100", "label": "impressions split"},
        {"value": "3", "label": "pages"},
    ]
    assert linked["priority"] == "p2"

    r = await client.get(URL)
    assert [row["id"] for row in r.json()["data"]] == [plain["id"], linked["id"]]
    r = await client.get(URL, params={"kind": "fix_split"})
    assert [row["id"] for row in r.json()["data"]] == [linked["id"]]
    r = await client.get(URL, params={"search": "espresso"})
    assert [row["id"] for row in r.json()["data"]] == [linked["id"]]

    r = await client.get(f"{URL}/{linked['id']}")
    assert r.json()["data"]["keyword"] == "espresso machine"
    r = await client.get(f"{URL}/sgs_missing0")
    assert r.status_code == 404

    r = await client.patch(f"{URL}/{plain['id']}", json={"rejectionReason": "No."})
    assert r.status_code == 400

    r = await client.patch(
        f"{URL}/{plain['id']}", json={"state": "rejected", "rejectionReason": "Brand name stays."}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["rejectionReason"] == "Brand name stays."

    r = await client.get(URL, params={"state": "rejected"})
    assert [row["id"] for row in r.json()["data"]] == [plain["id"]]

    r = await client.patch(f"{URL}/{plain['id']}", json={"state": "open"})
    assert "rejectionReason" not in r.json()["data"]

    r = await client.patch(f"{URL}/{linked['id']}", json={"state": "approved"})
    assert r.json()["data"]["state"] == "approved"

    r = await client.patch(
        f"{URL}/{linked['id']}", json={"ticketUrl": "https://github.com/acme/site/issues/7"}
    )
    assert r.json()["data"]["ticketUrl"] == "https://github.com/acme/site/issues/7"
    assert r.json()["data"]["state"] == "approved"
    r = await client.patch(f"{URL}/{linked['id']}", json={"ticketUrl": ""})
    assert "ticketUrl" not in r.json()["data"]

    r = await client.patch(f"{URL}/{linked['id']}", json={})
    assert r.status_code == 400

    r = await client.delete(f"{URL}/{linked['id']}")
    assert r.json()["data"] == {"id": linked["id"], "deleted": True}
    r = await client.delete(f"{URL}/{linked['id']}")
    assert r.status_code == 404


async def test_duplicates_are_refused_in_any_state(client, email):
    await setup_site(client, email)

    first = await create(
        client,
        "Pillar page for espresso machines",
        kind="fix_split",
        keyword="Espresso  Machine",
        urls=["https://example.com/b/", "https://example.com/a"],
    )
    r = await client.patch(
        f"{URL}/{first['id']}", json={"state": "rejected", "rejectionReason": "Not now."}
    )
    assert r.status_code == 200

    r = await client.post(
        URL,
        json={
            "title": "A different title",
            "suggestion": "S",
            "evidence": "E",
            "kind": "fix_split",
            "keyword": "espresso machine",
            "urls": ["https://example.com/A", "https://example.com/b"],
        },
    )
    assert r.status_code == 409
    message = r.json()["error"]["message"]
    assert first["id"] in message and "rejected" in message

    other = await create(
        client,
        "Pillar page for espresso machines",
        kind="new_page",
        keyword="espresso machine",
        urls=["https://example.com/a", "https://example.com/b"],
    )
    r = await client.patch(f"{URL}/{other['id']}", json={"kind": "fix_split"})
    assert r.status_code == 409

    r = await client.patch(f"{URL}/{other['id']}", json={"title": "Renamed"})
    assert r.status_code == 200
    assert r.json()["data"]["fingerprint"] == other["fingerprint"]


async def test_agent_saves_updates_and_deletes_suggestions(client, email):
    user_id, site_id = await setup_site(client, email)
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
        saved = await save_seo_suggestion(
            kind="improve_page",
            title="Merge thin tag pages",
            suggestion="Fold the tag pages into the category page.",
            evidence="Tag pages got 0 clicks in 90 days.",
            priority="p3",
            urls=["https://example.com/tag/x"],
        )
        assert saved.state == "open"
        assert saved.kind == "improve_page"

        with pytest.raises(HTTPException) as refused:
            await save_seo_suggestion(
                kind="improve_page",
                title="merge thin TAG pages",
                suggestion="Again.",
                evidence="Same.",
                urls=["https://example.com/tag/x/"],
            )
        assert refused.value.status_code == 409
        assert saved.id in refused.value.detail

        changed = await update_seo_suggestion(saved.id, state="done", priority="p1")
        assert (changed.state, changed.priority, changed.title) == (
            "done",
            "p1",
            "Merge thin tag pages",
        )

        assert (await delete_seo_suggestion(saved.id)).deleted
        with pytest.raises(HTTPException):
            await delete_seo_suggestion(saved.id)
    finally:
        reset_context(token)


async def test_a_paragraph_title_is_refused(client, email):
    await setup_site(client, email)
    long_title = "Three pages split the espresso machine search " * 3

    r = await client.post(URL, json={"title": long_title, "suggestion": "S", "evidence": "E"})
    assert r.status_code == 400
    message = r.json()["error"]["message"]
    assert f"`title` is {len(long_title.strip())} characters" in message
    assert "90 or fewer" in message
    assert "`suggestion` and `evidence`" in message

    exact = await create(client, "x" * 90)
    assert exact["title"] == "x" * 90

    r = await client.patch(f"{URL}/{exact['id']}", json={"title": long_title})
    assert r.status_code == 400
    assert "90 or fewer" in r.json()["error"]["message"]
