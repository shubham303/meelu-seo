from datetime import date

from src.providers.web_search.parallel import results_of, search_body


def test_search_body_sends_the_domains_and_the_date():
    body = search_body("which seo tool", ["reddit.com"], ["x.com"], date(2026, 10, 22))
    assert body["search_queries"] == ["which seo tool"]
    assert body["mode"] == "fast"
    assert body["advanced_settings"]["source_policy"] == {
        "include_domains": ["reddit.com"],
        "after_date": "2026-10-22",
    }
    open_web = search_body("which seo tool", [], ["reddit.com"], None)
    assert open_web["advanced_settings"]["source_policy"] == {"exclude_domains": ["reddit.com"]}
    assert "source_policy" not in search_body("q", [], [], None)["advanced_settings"]


def test_results_keep_one_row_per_url_with_its_date():
    body = {
        "results": [
            {
                "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
                "title": "Which SEO tool?",
                "publish_date": "2026-10-23",
                "excerpts": [" I need an SEO tool ", "", "for my shop"],
            },
            {"url": "https://www.reddit.com/r/SEO/comments/a1/x/", "title": "Duplicate"},
            {"url": "", "title": "No url"},
            {"url": "https://forum.example.org/t/1", "title": "", "excerpts": []},
        ]
    }
    assert results_of(body) == [
        {
            "url": "https://www.reddit.com/r/SEO/comments/a1/x/",
            "title": "Which SEO tool?",
            "excerpt": "I need an SEO tool\nfor my shop",
            "published_on": "2026-10-23",
        },
        {
            "url": "https://forum.example.org/t/1",
            "title": None,
            "excerpt": None,
            "published_on": None,
        },
    ]
