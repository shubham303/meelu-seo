from src.crawler_worker.extract import extract, shallow_reason, static_body_text
from src.crawler_worker.urls import crawlable, normalise, on_origin, same_host
from src.site_pages.repositories.versions import LatestPageVersion
from src.site_pages.service import page_changes

PAGE = """<!doctype html>
<html lang="en"><head>
<title>How to plant tomatoes</title>
<meta name="description" content="A short guide">
<meta name="robots" content="index,follow">
<link rel="canonical" href="/guides/tomatoes/">
<meta property="og:image" content="/img/hero.png">
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
 {"@type":"Article","headline":"Tomatoes","datePublished":"2024-03-01T10:00:00Z"},
 {"@type":"BreadcrumbList","itemListElement":[
   {"@type":"ListItem","item":{"@id":"https://shop.example.com/"}},
   {"@type":"ListItem","item":{"@id":"https://shop.example.com/guides"}}]}]}
</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ABC123"></script>
</head><body>
<header><nav><a href="/">Home</a><a href="/guides">Guides</a></nav></header>
<main>
<h1>How to plant tomatoes</h1>
<p>Start with <a href="/guides/soil?utm_source=x">good soil</a>. Water daily.</p>
<ul><li>Sun</li><li>Water</li></ul>
<img src="/img/a.png" alt="Seedling" width="300" height="200">
<a href="https://other.example.org/x" rel="nofollow">elsewhere</a>
</main>
<footer><a href="/privacy">Privacy</a></footer>
</body></html>"""


def test_extract_reads_the_page_like_the_app_did():
    url = "https://shop.example.com/guides/tomatoes"
    f = extract(PAGE, url, 200)

    assert f["title"] == "How to plant tomatoes"
    assert f["meta_description"] == "A short guide"
    assert f["canonical"] == "https://shop.example.com/guides/tomatoes"
    assert f["h1"] == ["How to plant tomatoes"]
    assert f["lang"] == "en"
    assert f["has_google_analytics"] is True
    assert set(f["schema_types"]) == {"Article", "BreadcrumbList"}
    assert f["published_at"] == "2024-03-01T10:00:00Z"
    assert f["social_meta"]["og:image"] == "https://shop.example.com/img/hero.png"
    assert f["images"] == [
        {
            "src": "https://shop.example.com/img/a.png",
            "alt": "Seedling",
            "width": 300,
            "height": 200,
        }
    ]
    assert f["body_text"].startswith(
        "# How to plant tomatoes\nStart with good soil. Water daily.\n- Sun"
    )
    assert len(f["content_hash"]) == 32

    regions = {link["url"]: link["region"] for link in f["out_links"]}
    assert regions["https://shop.example.com/guides/soil?utm_source=x"] == "body"
    assert regions["https://shop.example.com/privacy"] == "footer"
    assert regions["https://shop.example.com/guides"] in ("nav", "breadcrumb")
    body_link = next(link for link in f["out_links"] if link["region"] == "body")
    assert body_link["ordinal"] == 1
    assert "good soil" in body_link["context"]
    assert f["external_links"] == [
        {
            "url": "https://other.example.org/x",
            "anchor": "elsewhere",
            "rel": "nofollow",
            "region": "body",
        }
    ]


def test_same_text_gives_the_same_hash_and_scripts_do_not_count():
    url = "https://a.example.com/x"
    one = extract("<main><p>Hello world</p><script>var x=1</script></main>", url, 200)
    two = extract("<main><p>Hello   world</p></main>", url, 200)
    assert one["content_hash"] == two["content_hash"]
    assert shallow_reason(one) == "thin"


def test_static_body_text_reads_blocks_like_body_text():
    html = (
        "<html><body><main><h2>Plans</h2><p>Alpha  text.</p><ul><li>One</li></ul></main>"
        '<script type="application/ld+json">{"@type": "FAQPage"}</script>'
        "<script>document.body.append('later')</script></body></html>"
    )
    assert static_body_text(html) == extract(html, "https://a.example.com/x", 200)["body_text"]


def test_structured_data_and_templates_stay_out_of_the_page_text():
    html = (
        "<html><head>"
        '<script type="application/ld+json">{"@type": "LocalBusiness", "name": "Acme Bakery",'
        ' "telephone": "+1 555 0100", "address": {"streetAddress": "1 Main St"}}</script>'
        "</head><body><main><h1>Fresh bread</h1>"
        '<p>Not ready to sign up? <a href="/tools/audit">Run the free audit</a>. It is quick.</p>'
        "<template><p>Hidden template text</p></template>"
        "<style>p { color: red }</style><noscript><p>Enable JavaScript</p></noscript>"
        "</main></body></html>"
    )
    f = extract(html, "https://a.example.com/x", 200)

    assert f["body_text"] == (
        "# Fresh bread\nNot ready to sign up? Run the free audit. It is quick."
    )
    assert static_body_text(html) == f["body_text"]
    assert f["word_count"] == 15
    assert f["schema_types"] == ["LocalBusiness"]
    values = f["schema_nodes"][0]["values"]
    assert values["name"] == "Acme Bakery"
    assert values["telephone"] == "+1 555 0100"
    assert values["address"] == "streetAddress: 1 Main St"
    link = next(link for link in f["out_links"] if link["url"].endswith("/tools/audit"))
    assert link["context"] == "Not ready to sign up? Run the free audit. It is quick."


def test_urls_drop_tracking_and_trailing_slashes():
    assert (
        normalise("https://A.example.com/p/?utm_source=x&b=2&a=1#top")
        == "https://a.example.com/p?a=1&b=2"
    )
    assert on_origin("https://www.example.com/x", "https://example.com") == "https://example.com/x"
    assert same_host("https://example.com/a", "https://example.com/b")
    assert not crawlable("https://example.com/file.pdf")
    assert not crawlable("https://example.com/a/a/a")


def test_page_changes_names_what_moved():
    prior = LatestPageVersion(
        state={"title": "Old", "content_hash": "h1", "status": 200, "h1": ["A"]}, removed=False
    )
    gone = LatestPageVersion(state=prior.state, removed=True)
    assert page_changes(None, {"title": "New"}) == ["new"]
    assert page_changes(prior, {"title": "Old", "content_hash": "h1", "status": 200}) == []
    assert page_changes(prior, {"title": "New", "content_hash": "h2", "status": 200}) == [
        "body",
        "title",
    ]
    assert page_changes(prior, {"status": 404}) == ["status"]
    assert page_changes(prior, {"internal_link_urls": ["https://example.com/a"]}) == ["links"]
    assert page_changes(gone, {"title": "Old"}) == ["returned"]
    assert page_changes(gone, {"title": "New"}) == ["returned", "title"]


async def test_private_addresses_are_refused(monkeypatch):
    from src.crawler_worker.public_address import PublicAddressGuard
    from src.crawler_worker.settings import crawler_settings

    monkeypatch.setenv("MEELU_CRAWL_ALLOW_PRIVATE", "0")
    crawler_settings.cache_clear()
    guard = PublicAddressGuard()
    try:
        assert not await guard.is_public("http://127.0.0.1:5434/")
        assert not await guard.is_public("http://10.0.0.8/")
        assert not await guard.is_public("http://169.254.169.254/latest/meta-data")
        assert not await guard.is_public("http://[::1]/")
        assert not await guard.is_public("http://localhost/")
        assert await guard.is_public("http://8.8.8.8/")
    finally:
        crawler_settings.cache_clear()
