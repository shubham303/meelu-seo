from src.providers.web_search import openrouter_parallel
from src.providers.web_search.openrouter_parallel import OpenRouterParallelAdapter, results_of


def search_response(cost: float = 0.0012) -> dict:
    return {
        "content": [
            {"type": "server_tool_use", "name": "openrouter:web_search", "input": {"query": "q"}},
            {
                "type": "text",
                "text": "",
                "citations": [
                    {
                        "type": "web_search_result_location",
                        "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
                        "title": "Which SEO tool?",
                        "cited_text": "  I need an SEO tool  ",
                    },
                    {
                        "type": "web_search_result_location",
                        "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
                        "title": "Duplicate",
                    },
                    {"type": "other", "url": "https://skip.example"},
                    {"type": "web_search_result_location", "url": "", "title": "No url"},
                ],
            },
            {
                "type": "text",
                "text": "Summary",
                "citations": [
                    {
                        "type": "web_search_result_location",
                        "url": "https://www.reddit.com/r/SaaS/comments/b2/y",
                        "title": "",
                    }
                ],
            },
        ],
        "usage": {"input_tokens": 5000, "output_tokens": 60, "cost": cost},
    }


def test_results_are_the_cited_search_results_once_each():
    assert results_of(search_response()) == [
        {
            "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
            "title": "Which SEO tool?",
            "excerpt": "I need an SEO tool",
        },
        {"url": "https://www.reddit.com/r/SaaS/comments/b2/y", "title": None, "excerpt": None},
    ]


async def test_search_forces_one_fast_parallel_search_with_the_domain_filter(monkeypatch):
    seen = {}

    async def fake_request(provider_id, url, **kw):
        seen.update(url=url, body=kw["json_body"], headers=kw["headers"])
        return search_response()

    monkeypatch.setattr(openrouter_parallel, "vendor_request", fake_request)
    monkeypatch.setattr(openrouter_parallel.settings, "openrouter_api_key", "k")
    adapter = OpenRouterParallelAdapter()
    assert adapter.configured()

    res = await adapter.search("which seo tool", ["reddit.com"], [])

    assert seen["url"].endswith("/v1/messages")
    assert seen["headers"]["authorization"] == "Bearer k"
    body = seen["body"]
    assert body["tool_choice"] == {"type": "any"}
    assert body["thinking"] == {"type": "disabled"}
    assert "which seo tool" in body["messages"][0]["content"]
    assert body["tools"] == [
        {
            "type": "openrouter:web_search",
            "parameters": {
                "engine": "parallel",
                "mode": "fast",
                "max_results": 10,
                "allowed_domains": ["reddit.com"],
            },
        }
    ]
    assert len(res.data["results"]) == 2
    assert res.cost_micros == 1200


async def test_excluded_domains_go_to_the_tool_and_allowed_is_left_out(monkeypatch):
    seen = {}

    async def fake_request(provider_id, url, **kw):
        seen.update(body=kw["json_body"])
        return search_response()

    monkeypatch.setattr(openrouter_parallel, "vendor_request", fake_request)
    await OpenRouterParallelAdapter().search("q", [], ["reddit.com"])

    parameters = seen["body"]["tools"][0]["parameters"]
    assert parameters["excluded_domains"] == ["reddit.com"]
    assert "allowed_domains" not in parameters
