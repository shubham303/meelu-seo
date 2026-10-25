from datetime import date

from src.providers.registry import VendorResponse
from src.providers.web_search.service import web_search
from tests.conftest import signup


async def test_the_agent_web_search_tool_returns_results_and_charges(client, email, monkeypatch):
    from sqlalchemy import text

    from src.agent.context import AgentContext, reset_context, set_context
    from src.core.database import unit_of_work
    from src.providers.web_search.tools import web_search as web_search_tool

    await signup(client, email)
    async with unit_of_work() as db:
        user_id = (
            await db.execute(text('SELECT id FROM "user" WHERE email = :e'), {"e": email})
        ).scalar_one()
    adapter = web_search.adapters[0]
    seen = {}

    async def fake_search(query, allowed_domains, excluded_domains, after):
        seen.update(query=query, allowed=allowed_domains, after=after)
        return VendorResponse(
            {
                "results": [
                    {"url": "https://www.reddit.com/r/SEO/comments/a1/x/", "title": "Tools?"}
                ]
            },
            50_000,
        )

    monkeypatch.setattr(type(adapter), "configured", lambda self: True)
    monkeypatch.setattr(adapter, "search", fake_search)

    token = set_context(
        AgentContext(
            user_id=user_id,
            site_id=None,
            site_domain=None,
            site_status=None,
            role=None,
            schema=None,
            api_key="",
        )
    )
    try:
        found = await web_search_tool(
            " seo  tools ", allowed_domains=["Reddit.com"], after_date="2026-10-01"
        )
    finally:
        reset_context(token)

    assert found == {
        "results": [{"url": "https://www.reddit.com/r/SEO/comments/a1/x/", "title": "Tools?"}]
    }
    assert seen == {"query": "seo tools", "allowed": ["reddit.com"], "after": date(2026, 10, 1)}
    calls = (await client.get("/api/v1/providers/calls", params={"domain": "web-search"})).json()
    assert len(calls["data"]) == 1
