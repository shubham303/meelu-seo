import uuid

import pytest

from src.agent_runner.service import RUNNER_KEY_NAME, runner_key_service
from src.core.database import unit_of_work
from src.keys.repository import api_keys
from src.llm.own_keys import own_key_service
from src.llm.schemas import OwnModelResponse
from src.settings import settings
from tests.conftest import signup

TASK_FIELDS = {
    "id",
    "key",
    "title",
    "endpoint",
    "emptyHint",
    "draft",
    "params",
    "suggestions",
    "global",
    "promptSurface",
    "siteId",
    "status",
    "done",
    "sessionId",
    "createdAt",
    "updatedAt",
}


@pytest.fixture(autouse=True)
def sealing(monkeypatch):
    monkeypatch.setattr(settings, "encryption_key", "test-encryption-key")


async def user_id_of(client):
    return (await client.get("/api/auth/me")).json()["data"]["id"]


async def make_site(client, domain):
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": "Runner"}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


def task_body(site_id, **extra):
    return {
        "id": str(uuid.uuid4()),
        "key": "seo:ask",
        "title": "Ask about SEO",
        "endpoint": "/api/agent/ask-seo",
        "emptyHint": "Ask anything",
        "draft": {"keyword": "shoes"},
        "params": {"clusterId": "c1"},
        "suggestions": [{"label": "Chip", "prompt": "Do it"}],
        "global": False,
        "promptSurface": "seo",
        "siteId": site_id,
        **extra,
    }


async def test_agent_task_crud(client, email):
    await signup(client, email)
    site = await make_site(client, "runner-tasks.example")

    body = task_body(site["id"])
    r = await client.post("/api/v1/agent/tasks", json=body)
    assert r.status_code == 201, r.text
    created = r.json()["data"]
    assert set(created) == TASK_FIELDS | {"items"}
    assert created["id"] == body["id"]
    assert created["status"] == "idle"
    assert created["done"] is False
    assert created["sessionId"] is None
    assert created["global"] is False
    assert created["items"] == []

    r = await client.post("/api/v1/agent/tasks", json=body)
    assert r.status_code == 409

    glob = task_body(site["id"], id=str(uuid.uuid4()), title="Plan", **{"global": True})
    r = await client.post("/api/v1/agent/tasks", json=glob)
    assert r.status_code == 201
    assert r.json()["data"]["siteId"] is None

    r = await client.post(
        "/api/v1/agent/tasks", json=task_body("site_missing", id=str(uuid.uuid4()))
    )
    assert r.status_code == 404

    items = [{"kind": "user", "text": f"m{i}", "typed": True} for i in range(310)]
    r = await client.patch(
        f"/api/v1/agent/tasks/{body['id']}",
        json={"status": "running", "sessionId": "sess-1", "items": items},
    )
    assert r.status_code == 200, r.text
    updated = r.json()["data"]
    assert updated["status"] == "running"
    assert updated["sessionId"] == "sess-1"
    assert len(updated["items"]) == 300
    assert updated["items"][0]["text"] == "m10"

    r = await client.patch(f"/api/v1/agent/tasks/{body['id']}", json={"status": "bogus"})
    assert r.status_code == 400

    r = await client.get(f"/api/v1/agent/tasks/{body['id']}")
    assert r.json()["data"]["items"][-1]["text"] == "m309"

    r = await client.get("/api/v1/agent/tasks?page_size=30")
    listed = r.json()["data"]
    assert [t["id"] for t in listed] == [glob["id"], body["id"]]
    assert all("items" not in t for t in listed)

    r = await client.delete(f"/api/v1/agent/tasks/{body['id']}")
    assert r.json()["data"] == {"id": body["id"]}
    r = await client.get(f"/api/v1/agent/tasks/{body['id']}")
    assert r.status_code == 404


async def test_tasks_are_private_and_pruned(client, email, monkeypatch):
    await signup(client, email)
    site = await make_site(client, "runner-prune.example")
    monkeypatch.setattr(settings, "agent_runner_tasks_kept", 2)
    ids = []
    for _ in range(3):
        body = task_body(site["id"], id=str(uuid.uuid4()))
        ids.append(body["id"])
        assert (await client.post("/api/v1/agent/tasks", json=body)).status_code == 201
    r = await client.get("/api/v1/agent/tasks")
    assert [t["id"] for t in r.json()["data"]] == [ids[2], ids[1]]

    await signup(client, f"other-{email}")
    r = await client.get(f"/api/v1/agent/tasks/{ids[2]}")
    assert r.status_code == 404
    r = await client.patch(f"/api/v1/agent/tasks/{ids[2]}", json={"done": True})
    assert r.status_code == 404
    assert (await client.get("/api/v1/agent/tasks")).json()["data"] == []


async def test_runner_workspace_key_is_reused_and_reminted(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    async with unit_of_work() as db:
        first = await runner_key_service.workspace_key(db, user_id)
    async with unit_of_work() as db:
        again = await runner_key_service.workspace_key(db, user_id)
        assert again == first
        owner = await api_keys.find_owner(db, first)
        assert owner is not None and owner.user_id == user_id

    r = await client.get("/api/v1/keys?page_size=100")
    runner_keys = [k for k in r.json()["data"] if k["name"] == RUNNER_KEY_NAME]
    assert len(runner_keys) == 1
    async with unit_of_work() as db:
        await api_keys.delete(db, user_id, runner_keys[0]["id"])
    async with unit_of_work() as db:
        fresh = await runner_key_service.workspace_key(db, user_id)
    assert fresh != first
    async with unit_of_work() as db:
        assert await api_keys.find_owner(db, first) is None
        assert (await api_keys.find_owner(db, fresh)).user_id == user_id


async def test_own_llm_keys(client, email, monkeypatch):
    await signup(client, email)
    seen = []

    async def fake_models(provider, api_key):
        seen.append((provider, api_key))
        if api_key == "bad":
            from fastapi import HTTPException

            raise HTTPException(400, "Anthropic did not accept this API key.")
        if provider == "anthropic":
            return [
                OwnModelResponse(id="claude-sonnet-x", name="Sonnet"),
                OwnModelResponse(id="claude-haiku-x", name="Haiku"),
            ]
        return [OwnModelResponse(id="anthropic/claude-haiku-5.5", name="Haiku 5.5")]

    monkeypatch.setattr(own_key_service, "fetch_models", fake_models)

    r = await client.get("/api/v1/llm/own-keys")
    assert r.json()["data"] == {
        "anthropic": {"saved": False, "defaultModel": ""},
        "openrouter": {"saved": False, "defaultModel": ""},
    }

    r = await client.put("/api/v1/llm/own-keys/anthropic", json={})
    assert r.status_code == 400

    r = await client.put("/api/v1/llm/own-keys/anthropic", json={"apiKey": "bad"})
    assert r.status_code == 400

    r = await client.put(
        "/api/v1/llm/own-keys/anthropic", json={"apiKey": "sk-ant-api03-secretsecret1234"}
    )
    assert r.status_code == 200, r.text
    anthropic = r.json()["data"]["anthropic"]
    assert anthropic["saved"] is True
    assert anthropic["defaultModel"] == "claude-haiku-x"
    assert "secretsecret" not in anthropic["preview"]

    r = await client.put("/api/v1/llm/own-keys/anthropic", json={"defaultModel": "claude-sonnet-x"})
    assert r.json()["data"]["anthropic"]["defaultModel"] == "claude-sonnet-x"
    assert seen[-1] == ("anthropic", "sk-ant-api03-secretsecret1234")

    r = await client.put(
        "/api/v1/llm/own-keys/openrouter", json={"apiKey": "sk-or-v1-abcdefgh12345"}
    )
    assert r.json()["data"]["openrouter"]["defaultModel"] == "anthropic/claude-haiku-5.5"

    r = await client.get("/api/v1/llm/own-keys/anthropic/models")
    assert [m["id"] for m in r.json()["data"]] == ["claude-sonnet-x", "claude-haiku-x"]

    user_id = await user_id_of(client)
    async with unit_of_work() as db:
        own = await own_key_service.key(db, user_id, "anthropic")
        assert own.api_key == "sk-ant-api03-secretsecret1234"
        first = await own_key_service.first_key(db, user_id)
        assert first.provider == "anthropic"

    r = await client.put("/api/v1/llm/own-keys/mistral", json={"apiKey": "x"})
    assert r.status_code == 404

    r = await client.delete("/api/v1/llm/own-keys/anthropic")
    assert r.json()["data"]["anthropic"] == {"saved": False, "defaultModel": ""}

    r = await client.get("/api/v1/llm/preference")
    assert r.json()["data"] == {"defaultModel": "own:openrouter/anthropic/claude-haiku-5.5"}

    r = await client.put(
        "/api/v1/llm/preference", json={"defaultModel": "own:anthropic/claude-sonnet-x"}
    )
    assert r.status_code == 400

    r = await client.put("/api/v1/llm/preference", json={"defaultModel": "own:mistral/x"})
    assert r.status_code == 400

    r = await client.put(
        "/api/v1/llm/preference", json={"defaultModel": "own:openrouter/openai/gpt-x"}
    )
    assert r.status_code == 200, r.text
    assert (await client.get("/api/v1/llm/preference")).json()["data"] == {
        "defaultModel": "own:openrouter/openai/gpt-x"
    }

    r = await client.delete("/api/v1/llm/own-keys/openrouter")
    assert (await client.get("/api/v1/llm/preference")).json()["data"] == {
        "defaultModel": settings.llm_default_model
    }
