from tests.integration.site_pages.conftest import save_pages


def chain(n: int) -> list[dict]:
    pages = [
        {
            "url": "https://example.com/",
            "status": 200,
            "links": [{"url": "https://example.com/d1", "anchor": "1"}],
        }
    ]
    for i in range(1, n + 1):
        pages.append(
            {
                "url": f"https://example.com/d{i}",
                "status": 200,
                "links": [{"url": f"https://example.com/d{i + 1}", "anchor": str(i + 1)}],
            }
        )
    return pages


async def test_discovery_counts_orphans_unreachable_and_deep(client, site):
    pages = chain(5) + [
        {
            "url": "https://example.com/orphan",
            "status": 200,
            "inSitemap": True,
            "links": [{"url": "https://example.com/island", "anchor": "island"}],
        },
        {"url": "https://example.com/island", "status": 200, "links": []},
        {"url": "https://example.com/gone", "status": 404, "links": []},
    ]
    await save_pages(client, pages)
    r = await client.post("/api/v1/site/pages/graph", json={})
    assert r.status_code == 200

    r = await client.get("/api/v1/site/pages/discovery")
    assert r.status_code == 200, r.text
    d = r.json()["data"]

    assert d["homeFound"] is True
    assert d["live"] == 8
    assert d["orphans"] == 1
    assert d["unreachable"] == 1
    assert d["deepFrom"] == 4
    assert d["deep"] == 2
    assert {b.get("depth"): b["n"] for b in d["byDepth"]} == {
        0: 1,
        1: 1,
        2: 1,
        3: 1,
        4: 1,
        5: 1,
        None: 2,
    }

    async def reach(which: str) -> list[dict]:
        r = await client.get(f"/api/v1/site/pages/reach?list={which}")
        assert r.status_code == 200, r.text
        return r.json()["data"]

    orphans = await reach("orphans")
    assert [p["url"] for p in orphans] == ["https://example.com/orphan"]
    assert orphans[0]["inSitemap"] is True
    assert [p["url"] for p in await reach("unreachable")] == ["https://example.com/island"]
    deep = await reach("deep")
    assert [p["url"] for p in deep] == ["https://example.com/d5", "https://example.com/d4"]
    assert deep[0]["depth"] == 5
    broken = await reach("broken")
    assert [p["url"] for p in broken] == ["https://example.com/gone"]
    assert broken[0]["status"] == 404
    assert [p["url"] for p in await reach("sitemap-dead")] == []

    r = await client.get("/api/v1/site/pages/reach?list=deep&pageSize=1&page=2")
    assert [p["url"] for p in r.json()["data"]] == ["https://example.com/d4"]
    assert r.json()["pagination"]["total"] == 2

    r = await client.get("/api/v1/site/pages/reach?list=nope")
    assert r.status_code in (400, 422)


async def test_discovery_on_empty_site(client, site):
    r = await client.get("/api/v1/site/pages/discovery")
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["homeFound"] is False
    assert d["orphans"] == 0 and d["deep"] == 0 and d["unreachable"] == 0
    assert d["byDepth"] == []
