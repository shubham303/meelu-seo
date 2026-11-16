import uuid

from src.agent_schedule.definitions import SEED
from src.agent_schedule.repository import site_agent_runs
from src.agent_schedule.schemas import RunChanges, RunEventDraft
from src.agent_schedule.service import agent_schedule_service, ended
from src.core.database import unit_of_work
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
    for path in ("/api/v1/admin/runs/summary", "/api/v1/admin/runs/arun_x"):
        r = await client.get(path)
        assert r.status_code == 403, path
    r = await client.get("/api/v1/admin/runs/arun_x/events")
    assert r.status_code == 403
    r = await client.post("/api/v1/admin/sites/site_x/agent-runs", json={"agentKey": "site-audit"})
    assert r.status_code == 403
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
    assert {
        "modelRuns",
        "waiting",
        "skipped",
        "failed",
        "approvalRate",
        "prompt",
        "version",
    } <= set(fading)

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
    assert me["credits"]["monthlyGrant"] == 12_500
    assert me["credits"]["balance"] == 12_500

    r = await client.post(
        f"/api/v1/admin/users/{me['id']}/credits", json={"credits": 250, "note": "Thanks"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["credits"]["balance"] == 12_750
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


async def owned_site(client, email, plan="pro"):
    await signup(client, email, plan=plan)
    domain = f"owner-{uuid.uuid4().hex[:8]}.com"
    r = await client.post("/api/v1/sites", json={"markets": ["US"], "domain": domain, "name": "O"})
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def queue(client, site, key):
    r = await client.post(
        "/api/v1/site/agent-runs", json={"agentKey": key}, headers={"x-meelu-site": site["id"]}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]["id"]


async def test_admin_sees_every_users_runs_and_transcripts(client, email, monkeypatch):
    admin = f"boss-{uuid.uuid4().hex[:8]}@example.com"
    monkeypatch.setattr(settings, "meelu_admin_emails", admin)
    alice_email = f"alice-{email}"
    bob_email = f"bob-{email}"
    alice = await owned_site(client, alice_email)
    fading = await queue(client, alice, "fading-pages")
    audit = await queue(client, alice, "site-audit")
    bob = await owned_site(client, bob_email)
    bobs = await queue(client, bob, "fading-pages")

    async with unit_of_work() as db:
        await site_agent_runs.update(db, fading, ended("done", summary="Two pages are fading."))
        await site_agent_runs.update(db, audit, RunChanges(status="running"))
        await agent_schedule_service.record_events(
            db,
            fading,
            1,
            [
                RunEventDraft(kind="brief", data={"text": "Pages to look at."}),
                RunEventDraft(kind="text", data={"text": "Looking now."}),
                RunEventDraft(kind="note", data={"text": "Done."}),
            ],
        )

    r = await client.get("/api/v1/admin/runs", params={"q": alice["domain"]})
    assert r.status_code == 403

    await signup(client, admin)

    r = await client.get("/api/v1/admin/runs", params={"q": email, "limit": 100})
    assert r.status_code == 200, r.text
    rows = {x["id"]: x for x in r.json()["data"]}
    assert set(rows) == {fading, audit, bobs}
    assert rows[fading]["email"] == alice_email
    assert rows[fading]["domain"] == alice["domain"]
    assert rows[fading]["desk"] == "seo"
    assert rows[fading]["agentName"] == "Fading pages"
    assert rows[fading]["summary"] == "Two pages are fading."
    assert rows[bobs]["email"] == bob_email
    assert {"tokensIn", "tokensOut", "userId", "siteId"} <= set(rows[bobs])
    assert list(rows) == [bobs, audit, fading]

    async def ids(**params):
        r = await client.get("/api/v1/admin/runs", params={"q": email, **params})
        assert r.status_code == 200, r.text
        return {x["id"] for x in r.json()["data"]}

    assert await ids(q=bob["domain"]) == {bobs}
    assert await ids(siteId=alice["id"]) == {fading, audit}
    assert await ids(userId=rows[bobs]["userId"]) == {bobs}
    assert await ids(agent="fading-pages") == {fading, bobs}
    assert await ids(desk="seo") == {fading, bobs}
    assert await ids(status=["done", "running"]) == {fading, audit}
    assert await ids(createdAfter="2100-01-01T00:00:00Z") == set()
    assert await ids(createdBefore="2100-01-01T00:00:00Z") == {fading, audit, bobs}

    r = await client.get("/api/v1/admin/runs/summary", params={"q": email})
    assert r.status_code == 200, r.text
    assert r.json()["data"] == {
        "total": 3,
        "done": 1,
        "waiting": 0,
        "skipped": 0,
        "failed": 0,
        "stopped": 0,
        "active": 2,
    }
    r = await client.get("/api/v1/admin/runs/summary", params={"q": email, "agent": "site-audit"})
    assert r.json()["data"]["total"] == 1

    r = await client.get(f"/api/v1/admin/runs/{bobs}")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["domain"] == bob["domain"]
    r = await client.get("/api/v1/admin/runs/arun_missing")
    assert r.status_code == 404

    r = await client.get(f"/api/v1/admin/runs/{fading}/events", params={"limit": 2})
    assert r.status_code == 200, r.text
    page = r.json()["data"]
    assert page["run"]["email"] == alice_email
    assert [e["kind"] for e in page["events"]] == ["brief", "text"]
    assert page["hasMore"] is True
    r = await client.get(f"/api/v1/admin/runs/{fading}/events", params={"after": 2})
    assert [e["seq"] for e in r.json()["data"]["events"]] == [3]
    r = await client.get("/api/v1/admin/runs/arun_missing/events")
    assert r.status_code == 404


async def test_admin_runs_an_agent_on_another_users_site(client, email, monkeypatch):
    admin = f"boss-{uuid.uuid4().hex[:8]}@example.com"
    monkeypatch.setattr(settings, "meelu_admin_emails", admin)
    owner = await owned_site(client, email)
    free = await owned_site(client, f"free-{email}", plan="free")
    await signup(client, admin)

    r = await client.post(
        f"/api/v1/admin/sites/{owner['id']}/agent-runs", json={"agentKey": "fading-pages"}
    )
    assert r.status_code == 201, r.text
    run = r.json()["data"]
    assert run["siteId"] == owner["id"]
    assert run["email"] == email
    assert run["status"] == "queued"

    r = await client.post(
        f"/api/v1/admin/sites/{owner['id']}/agent-runs", json={"agentKey": "fading-pages"}
    )
    assert r.status_code == 409
    r = await client.post(
        f"/api/v1/admin/sites/{free['id']}/agent-runs", json={"agentKey": "fading-pages"}
    )
    assert r.status_code == 409
    assert "site owner's plan" in r.json()["error"]["message"]
    r = await client.post(
        f"/api/v1/admin/sites/{free['id']}/agent-runs", json={"agentKey": "site-audit"}
    )
    assert r.status_code == 201, r.text
    r = await client.post("/api/v1/admin/sites/site_missing/agent-runs", json={"agentKey": "x"})
    assert r.status_code == 404

    r = await client.get("/api/v1/admin/sites", params={"q": free["domain"]})
    assert [s["id"] for s in r.json()["data"]] == [free["id"]]
    assert r.json()["pagination"]["total"] == 1
