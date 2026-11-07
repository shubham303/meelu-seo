from tests.integration.site_pages.conftest import list_pages, prune, save_pages, start_visit_sweep


async def test_sweep_marks_and_prunes(client, site):
    await save_pages(
        site,
        [
            {"url": "https://example.com/keep", "status": 200},
            {"url": "https://example.com/also-keep", "status": 200},
            {"url": "https://example.com/stale", "status": 200},
        ],
    )

    assert await prune(site) == {"deleted": 0}

    assert await start_visit_sweep(site) == {"reset": 3}

    await save_pages(
        site,
        [
            {"url": "https://example.com/keep", "status": 200},
            {"url": "https://example.com/also-keep", "status": 200},
        ],
    )

    assert await prune(site) == {"deleted": 1}

    body = await list_pages(client)
    assert [p["url"] for p in body["data"]] == [
        "https://example.com/also-keep",
        "https://example.com/keep",
    ]

    assert await prune(site) == {"deleted": 0}
