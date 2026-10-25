from src.providers.registry import VendorResponse
from src.providers.web_search.service import web_search
from tests.conftest import signup


async def test_web_search_returns_results_logs_the_call_and_charges(client, email, monkeypatch):
    await signup(client, email)
    adapter = web_search.adapters[0]
    seen = {}

    async def fake_search(query, allowed_domains, excluded_domains):
        seen.update(query=query, allowed=allowed_domains, excluded=excluded_domains)
        return VendorResponse(
            {
                "results": [
                    {
                        "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
                        "title": "Which SEO tool?",
                        "excerpt": "I need an SEO tool",
                    },
                    {"url": "https://www.reddit.com/r/SaaS/comments/b2/y", "title": None},
                ]
            },
            50_000,
        )

    monkeypatch.setattr(type(adapter), "configured", lambda self: True)
    monkeypatch.setattr(adapter, "search", fake_search)

    r = await client.post(
        "/api/v1/providers/web-search",
        json={"query": "  which   seo tool ", "allowedDomains": ["Reddit.com", " reddit.com "]},
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["results"] == [
        {
            "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
            "title": "Which SEO tool?",
            "excerpt": "I need an SEO tool",
        },
        {"url": "https://www.reddit.com/r/SaaS/comments/b2/y"},
    ]
    assert seen == {"query": "which seo tool", "allowed": ["reddit.com"], "excluded": []}

    calls = (await client.get("/api/v1/providers/calls", params={"domain": "web-search"})).json()
    assert [(c["capability"], c["cacheHit"]) for c in calls["data"]] == [("search", False)]
    balance = (await client.get("/api/v1/credits")).json()["data"]["balanceUsd"]
    assert balance < 5.0


async def test_web_search_rejects_an_empty_query(client, email):
    await signup(client, email)
    r = await client.post("/api/v1/providers/web-search", json={"query": "   "})
    assert r.status_code in (400, 422)
