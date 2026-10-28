from src.settings import settings


async def test_server_info_needs_no_sign_in(client, monkeypatch):
    monkeypatch.setattr(settings, "agent_public_url", "https://agent.example.com/mcp/")
    monkeypatch.setattr(settings, "billing_enabled", False)

    r = await client.get("/api/v1/server")

    assert r.status_code == 200, r.text
    assert r.json()["data"] == {
        "agentMcpUrl": "https://agent.example.com/mcp/",
        "billingEnabled": False,
        "localSeoEnabled": False,
    }


async def test_server_info_without_a_public_agent_url(client, monkeypatch):
    monkeypatch.setattr(settings, "agent_public_url", "")

    r = await client.get("/api/v1/server")

    assert r.json()["data"]["agentMcpUrl"] is None
