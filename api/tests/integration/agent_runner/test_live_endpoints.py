from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from src.agent_runner import live_endpoints
from src.agent_runner.app import app as runner_app
from src.agent_runner.hub import hub
from src.core.database import unit_of_work
from tests.conftest import signup


async def test_runner_routes_need_a_signed_in_user():
    async with AsyncClient(transport=ASGITransport(app=runner_app), base_url="https://test") as c:
        r = await c.post("/api/v1/agent/runner/turns", json={"action": "ask-seo", "message": "hi"})
        assert r.status_code == 401


async def test_runner_routes(client, email, monkeypatch):
    await signup(client, email)
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    site = (
        await client.post(
            "/api/v1/sites",
            json={"markets": ["US"], "domain": "runner-live.example", "name": "Live"},
        )
    ).json()["data"]
    async with AsyncClient(
        transport=ASGITransport(app=runner_app), base_url="https://test", cookies=client.cookies
    ) as runner:
        r = await runner.post("/api/v1/agent/runner/turns/nope/abort")
        assert r.json()["data"] == {"ok": False}

        r = await runner.post("/api/v1/agent/runner/permissions/nope", json={"decision": "allow"})
        assert r.json()["data"] == {"ok": False}
        r = await runner.post("/api/v1/agent/runner/permissions/nope", json={"decision": "maybe"})
        assert r.status_code == 400

        _, future = hub.ask(user_id, "save_note")
        request_id = next(k for k, v in hub._pending.items() if v.future is future)
        r = await runner.post(
            f"/api/v1/agent/runner/permissions/{request_id}", json={"decision": "always"}
        )
        assert r.json()["data"] == {"ok": True}
        assert future.result() == "allow"
        assert hub.granted(user_id, "save_note")

        r = await runner.post(
            "/api/v1/agent/runner/turns",
            json={"action": "ask-seo", "siteId": "site_missing", "message": "hi"},
        )
        assert r.status_code == 404

        started: list[tuple[str, str]] = []
        monkeypatch.setattr(
            live_endpoints, "start_describe", lambda u, s: started.append((u, s)) or True
        )
        r = await runner.post(f"/api/v1/agent/runner/sites/{site['id']}/describe")
        assert r.json()["data"] == {"started": True}
        assert started == [(user_id, site["id"])]

        async with unit_of_work() as db:
            await db.execute(
                text("UPDATE site SET status = 'disabled' WHERE id = :s"), {"s": site["id"]}
            )
        r = await runner.post(
            "/api/v1/agent/runner/turns",
            json={"action": "ask-seo", "siteId": site["id"], "message": "hi"},
        )
        assert r.status_code == 402
        assert r.json()["error"]["code"] == "site_disabled"
