import uuid

from src.agent_schedule.definitions import SEED
from src.settings import settings
from tests.conftest import signup

ADMIN_PATHS = (
    "/api/v1/admin/agents",
    "/api/v1/admin/runs",
    "/api/v1/admin/users",
    "/api/v1/admin/sites",
    "/api/v1/admin/spend",
)


async def test_non_admin_is_refused(client, email, monkeypatch):
    monkeypatch.setattr(settings, "meelu_admin_emails", "boss@example.com")
    await signup(client, email)

    r = await client.get("/api/v1/admin/me")
    assert r.status_code == 200
    assert r.json()["data"] == {"admin": False}

    for path in ADMIN_PATHS:
        r = await client.get(path)
        assert r.status_code == 403, path
    r = await client.patch("/api/v1/admin/agents/patterns", json={"enabled": False})
    assert r.status_code == 403


async def test_admin_reads_and_edits(client, email, monkeypatch):
    monkeypatch.setattr(settings, "meelu_admin_emails", f" other@example.com , {email.upper()} ")
    await signup(client, email)
    domain = f"admin-{uuid.uuid4().hex[:8]}.com"
    r = await client.post("/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": "A"})
    site = r.json()["data"]
    await client.put(
        "/api/v1/site/desks/seo", json={"enabled": True}, headers={"x-meelu-site": site["id"]}
    )
    await client.post(
        "/api/v1/site/agent-runs",
        json={"agentKey": "fading-pages"},
        headers={"x-meelu-site": site["id"]},
    )

    r = await client.get("/api/v1/admin/me")
    assert r.json()["data"] == {"admin": True}

    r = await client.get("/api/v1/admin/agents")
    assert r.status_code == 200, r.text
    agents = {a["key"]: a for a in r.json()["data"]}
    assert set(agents) == {d.key for d in SEED}
    fading = agents["fading-pages"]
    assert fading["runs"] >= 1
    assert fading["sitesOn"] >= 1
    assert {"modelRuns", "skipped", "failed", "approvalRate", "prompt", "version"} <= set(fading)

    version = agents["patterns"]["version"]
    r = await client.patch(
        "/api/v1/admin/agents/patterns",
        json={"prompt": agents["patterns"]["prompt"] + " Keep it short.", "everyDays": 45},
    )
    assert r.status_code == 200, r.text
    patched = r.json()["data"]
    assert patched["version"] == version + 1
    assert patched["everyDays"] == 45
    assert patched["prompt"].endswith("Keep it short.")

    r = await client.patch("/api/v1/admin/agents/patterns", json={"everyDays": 30})
    assert r.json()["data"]["version"] == version + 1
    r = await client.patch(
        "/api/v1/admin/agents/patterns", json={"prompt": agents["patterns"]["prompt"]}
    )
    assert r.json()["data"]["version"] == version + 2
    r = await client.patch("/api/v1/admin/agents/patterns", json={"check": "nope"})
    assert r.status_code == 400
    r = await client.patch("/api/v1/admin/agents/nope", json={"enabled": False})
    assert r.status_code == 404
    r = await client.patch("/api/v1/admin/agents/patterns", json={"everyDays": 0})
    assert r.status_code == 400

    r = await client.get("/api/v1/admin/runs", params={"status": "queued"})
    assert r.status_code == 200, r.text
    mine = [x for x in r.json()["data"] if x["siteId"] == site["id"]]
    assert mine[0]["domain"] == domain
    assert mine[0]["agentName"] == "Fading pages"
    assert r.json()["pagination"]["total"] >= 1

    r = await client.get("/api/v1/admin/users", params={"limit": 100})
    assert r.status_code == 200, r.text
    me = next(u for u in r.json()["data"] if u["email"] == email)
    assert me["sites"] == 1
    assert me["recentRuns"] == 1
    assert me["plan"]["key"] == "pro"
    assert me["credits"]["monthlyGrant"] == 10_000
    assert me["credits"]["balance"] == 10_000

    r = await client.post(
        f"/api/v1/admin/users/{me['id']}/credits", json={"credits": 250, "note": "Thanks"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["credits"]["balance"] == 10_250
    assert r.json()["data"]["credits"]["extraCredits"] == 250
    r = await client.post(f"/api/v1/admin/users/{me['id']}/credits", json={"credits": 0})
    assert r.status_code == 400

    r = await client.get("/api/v1/admin/sites", params={"limit": 100})
    assert r.status_code == 200, r.text
    row = next(s for s in r.json()["data"] if s["id"] == site["id"])
    assert row["ownerEmail"] == email
    assert row["desks"] == ["seo"]
    assert row["recentRuns"] == 1

    r = await client.get("/api/v1/admin/spend", params={"days": 7})
    assert r.status_code == 200, r.text
    spend = r.json()["data"]
    assert spend["days"] == 7
    assert {"vendorMicros", "modelMicros", "vendors", "models", "sites"} <= set(spend)
    assert "agentKey" not in str(spend)

    await client.patch("/api/v1/admin/agents/patterns", json={"everyDays": 30, "enabled": True})
