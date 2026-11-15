from datetime import date

import pytest
from pydantic import ValidationError

from src.agent.context import AgentContext, reset_context, set_context
from src.analytics.repositories.insights import analytics_insights
from src.analytics.schemas.insights import InsightCreateRequest, InsightFact
from src.analytics.service import analytics_insight_service
from src.analytics.tools import save_insight
from src.core.database import unit_of_work
from tests.conftest import signup

URL = "/api/v1/analytics/insights"


async def setup_site(client, email, domain="example.com"):
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": "Example"}
    )
    assert r.status_code == 201, r.text
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    return user_id, r.json()["data"]["id"]


def insight(**extra):
    return {
        "agentKey": "what-changed",
        "kind": "drop",
        "area": "search",
        "title": "Clicks to /pricing fell 38% after the title change",
        "body": "Fewer people clicked the pricing page from Google after its title changed.",
        "how": "Search Console clicks, 28 days before and after Nov 1.",
        "confidence": "high",
        "metric": "organic clicks to /pricing",
        "period": "2026-10-04 to 2026-10-31 vs 2026-11-01 to 2026-11-28",
        "event": "title changed",
        "eventDate": "2026-11-01",
        "facts": [{"value": "-38%", "label": "clicks"}, {"value": "412", "label": "clicks lost"}],
        **extra,
    }


async def test_insights_lifecycle(client, email):
    await setup_site(client, email)

    r = await client.post(URL, json=insight(confidence="low"))
    assert r.status_code == 400
    assert "high or moderate" in r.json()["error"]["message"]

    r = await client.post(URL, json=insight(kind="guess"))
    assert r.status_code == 400

    r = await client.post(URL, json=insight())
    assert r.status_code == 201, r.text
    drop = r.json()["data"]
    assert drop["state"] == "new"
    assert drop["eventDate"] == "2026-11-01"
    assert drop["facts"][0] == {"value": "-38%", "label": "clicks"}
    assert len(drop["fingerprint"]) == 64
    assert "suggestionRef" not in drop

    r = await client.post(
        URL, json=insight(title="Reworded title", metric="Organic  CLICKS to /pricing")
    )
    assert r.status_code == 409
    assert drop["id"] in r.json()["error"]["message"]

    r = await client.post(
        URL,
        json=insight(
            kind="win",
            area="traffic",
            confidence="moderate",
            metric="sessions from LinkedIn",
            event=None,
            eventDate=None,
            facts=[],
        ),
    )
    assert r.status_code == 201, r.text
    win = r.json()["data"]

    r = await client.get(URL)
    assert [row["id"] for row in r.json()["data"]] == [win["id"], drop["id"]]
    r = await client.get(URL, params={"area": "search"})
    assert [row["id"] for row in r.json()["data"]] == [drop["id"]]
    r = await client.get(URL, params={"kind": "win"})
    assert [row["id"] for row in r.json()["data"]] == [win["id"]]
    r = await client.get(URL, params={"area": "nowhere"})
    assert r.status_code == 400

    r = await client.get(f"{URL}/{drop['id']}")
    assert r.json()["data"]["title"] == drop["title"]
    r = await client.get(f"{URL}/ins_missing0")
    assert r.status_code == 404

    r = await client.patch(f"{URL}/{drop['id']}", json={"state": "useful"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["state"] == "useful"
    r = await client.patch(f"{URL}/{drop['id']}", json={"state": "loved"})
    assert r.status_code == 400
    r = await client.get(URL, params={"state": "useful"})
    assert [row["id"] for row in r.json()["data"]] == [drop["id"]]

    r = await client.delete(f"{URL}/{win['id']}")
    assert r.json()["data"] == {"id": win["id"], "deleted": True}
    r = await client.delete(f"{URL}/{win['id']}")
    assert r.status_code == 404


async def test_insights_are_scoped_to_the_site(client, email):
    await setup_site(client, email)
    r = await client.post(URL, json=insight())
    first = r.json()["data"]

    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "other.example", "name": "Other"}
    )
    other = r.json()["data"]["id"]
    headers = {"x-meelu-site": other}
    r = await client.get(URL, headers=headers)
    assert r.json()["data"] == []
    r = await client.get(f"{URL}/{first['id']}", headers=headers)
    assert r.status_code == 404
    r = await client.post(URL, json=insight(), headers=headers)
    assert r.status_code == 201


async def test_save_insight_tool_dedupes_and_refuses_low_confidence(client, email):
    user_id, site_id = await setup_site(client, email)
    token = set_context(
        AgentContext(
            user_id=user_id,
            site_id=site_id,
            site_domain="example.com",
            site_status="active",
            role="",
            schema="",
            api_key="test",
        )
    )
    args = {
        "kind": "pattern",
        "area": "signups",
        "title": "Signups peak on Tuesdays",
        "body": "Tuesday brings twice the signups of any other weekday.",
        "how": "GA4 sign_up events per weekday over 12 weeks.",
        "confidence": "moderate",
        "metric": "sign_up events by weekday",
        "period": "last 12 weeks",
        "facts": [InsightFact(value="2x", label="Tuesday vs average")],
    }
    try:
        first = await save_insight(**args)
        assert first.saved is True
        assert first.insight.agent_key == "chat"
        assert first.insight.confidence == "moderate"

        again = await save_insight(**{**args, "title": "Tuesday is the best day"})
        assert again.saved is False
        assert "Already saved" in again.message
        assert again.insight.id == first.insight.id

        dated = await save_insight(
            **args, event_date=date(2026, 11, 1), event="launch", agent_key="patterns"
        )
        assert dated.saved is True
        assert dated.insight.agent_key == "patterns"

        with pytest.raises(ValidationError, match="high or moderate"):
            await save_insight(**{**args, "confidence": "low"})
    finally:
        reset_context(token)

    r = await client.get(URL)
    assert r.json()["pagination"]["total"] == 2


async def test_a_racing_duplicate_is_reported_as_already_saved(client, email, monkeypatch):
    user_id, site_id = await setup_site(client, email)
    r = await client.post(URL, json=insight())
    first = r.json()["data"]

    async def unseen(*_):
        return None

    real = analytics_insights.get_by_fingerprint
    calls = iter([unseen, real])
    monkeypatch.setattr(analytics_insights, "get_by_fingerprint", lambda *a: next(calls)(*a))
    async with unit_of_work() as db:
        result = await analytics_insight_service.save(
            db, user_id, site_id, InsightCreateRequest.model_validate(insight())
        )
    assert result.saved is False
    assert result.insight.id == first["id"]


async def test_a_paragraph_insight_title_is_refused(client, email):
    await setup_site(client, email)
    long_title = "Clicks to the pricing page fell sharply after the title changed on Nov 1 " * 2

    r = await client.post(URL, json=insight(title=long_title))
    assert r.status_code == 400
    message = r.json()["error"]["message"]
    assert "90 or fewer" in message
    assert "`body`" in message

    with pytest.raises(ValidationError, match="90 or fewer"):
        InsightCreateRequest.model_validate(insight(title=long_title))
