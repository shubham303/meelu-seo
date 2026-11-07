from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import signup
from tests.integration.seo.conftest import ingest_search_rows
from tests.integration.site_structure.helpers import seed_embedded_chunk, vector
from tests.integration.technical_seo.conftest import seed_pages, user_id_of

BASE = "/api/v1/site/seo/cannibalization"


def day_ago(n: int) -> str:
    return (datetime.now(UTC).date() - timedelta(days=n)).isoformat()


def row(query, page, clicks, impressions, position):
    return {
        "query": query,
        "page": page,
        "device": "DESKTOP",
        "country": "usa",
        "clicks": clicks,
        "impressions": impressions,
        "position": position,
    }


def day_batch(day: str, rows: list[dict]) -> dict:
    pages: dict[str, dict] = {}
    for r in rows:
        g = pages.setdefault(r["page"], {"page": r["page"], "clicks": 0, "impressions": 0, "w": 0})
        g["clicks"] += r["clicks"]
        g["impressions"] += r["impressions"]
        g["w"] += r["position"] * r["impressions"]
    clicks = sum(r["clicks"] for r in rows)
    impressions = sum(r["impressions"] for r in rows)
    return {
        "day": day,
        "rows": rows,
        "totals": [
            {
                "device": "DESKTOP",
                "clicks": clicks,
                "impressions": impressions,
                "position": sum(r["position"] * r["impressions"] for r in rows) / impressions,
            }
        ],
        "pages": [
            {
                "page": g["page"],
                "clicks": g["clicks"],
                "impressions": g["impressions"],
                "position": g["w"] / g["impressions"],
            }
            for g in pages.values()
        ],
    }


PRICING = "https://example.com/pricing"
BLOG = "https://example.com/blog/beans"


async def make_site(client):
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "example.com", "name": "Example"}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def test_queries_without_search_data(client, email):
    await signup(client, email)
    await make_site(client)

    r = await client.get(f"{BASE}/queries")
    assert r.status_code == 200, r.text
    assert r.json()["data"] == {"hasData": False, "days": 28, "total": 0, "rows": []}


async def test_queries_split_between_pages(client, email):
    await signup(client, email)
    site = await make_site(client)
    user_id = await user_id_of(email)
    ids = await seed_pages(site["id"], user_id, [{"url": PRICING, "title": "Pricing"}])

    batch = {
        "days": [
            day_batch(
                day_ago(4),
                [
                    row("espresso machine", PRICING, 6, 60, 5),
                    row("espresso machine", BLOG + "/", 2, 80, 8),
                    row("espresso machine", "https://example.com/about", 0, 3, 40),
                    row("coffee grinder", PRICING, 20, 200, 3),
                    row("grinder burr", "https://example.com/a", 0, 15, 25),
                    row("grinder burr", "https://example.com/b", 0, 10, 30),
                    row("tiny query", "https://example.com/a", 0, 5, 4),
                    row("tiny query", "https://example.com/b", 0, 5, 4),
                ],
            ),
            day_batch(day_ago(3), [row("espresso machine", PRICING, 4, 40, 5)]),
        ]
    }
    await ingest_search_rows(site["id"], batch)

    r = await client.get(f"{BASE}/queries")
    assert r.status_code == 200, r.text
    body = r.json()["data"]
    assert body["hasData"] is True
    assert body["days"] == 28
    assert body["lastDay"] == day_ago(3)
    assert body["total"] == 2
    first, second = body["rows"]

    assert first["query"] == "espresso machine"
    assert first["impressions"] == 180
    assert first["clicks"] == 12
    assert first["split"] == pytest.approx(1 - 100 / 180)
    assert first["score"] == pytest.approx(180 * (1 - 100 / 180))
    top, other = first["pages"]
    assert top["page"] == PRICING
    assert top["pageId"] == ids[PRICING]
    assert top["title"] == "Pricing"
    assert top["impressions"] == 100
    assert top["clickShare"] == pytest.approx(10 / 12)
    assert top["impressionShare"] == pytest.approx(100 / 180)
    assert top["position"] == pytest.approx(5)
    assert other["page"] == BLOG
    assert "pageId" not in other
    assert other["position"] == pytest.approx(8)

    assert second["query"] == "grinder burr"
    assert second["score"] == pytest.approx(25 * 0.4 * 0.2)
    assert all("clickShare" not in p for p in second["pages"])

    r = await client.get(f"{BASE}/queries", params={"search": "burr", "limit": 1})
    body = r.json()["data"]
    assert body["total"] == 1
    assert [q["query"] for q in body["rows"]] == ["grinder burr"]


async def seed_index_status(site_id, user_id, page_id, index_state, google_canonical=None):
    from src.core.database import SessionLocal
    from src.core.ids import uid
    from src.seo.site_search.models.site_page_index_status import SitePageIndexStatus

    async with SessionLocal() as db:
        now = datetime.now(UTC)
        db.add(
            SitePageIndexStatus(
                id=uid("pidx"),
                user_id=user_id,
                site_id=site_id,
                page_id=page_id,
                index_state=index_state,
                google_canonical=google_canonical,
                created_at=now,
                updated_at=now,
            )
        )
        await db.commit()


async def test_near_duplicates(client, email):
    await signup(client, email)
    site = await make_site(client)
    user_id = await user_id_of(email)
    u = "https://example.com"
    ids = await seed_pages(
        site["id"],
        user_id,
        [
            {"url": f"{u}/a", "title": "Same", "content_hash": "dup", "canonical": f"{u}/a"},
            {"url": f"{u}/b", "title": "Same", "content_hash": "dup", "inlinks": 4},
            {"url": f"{u}/c", "title": "Best espresso", "h1": ["Espresso"], "inlinks": 9},
            {"url": f"{u}/d", "title": "Best espresso machines", "h1": ["espresso"]},
            {"url": f"{u}/e", "title": "Points away", "canonical": f"{u}/c"},
            {"url": f"{u}/f", "title": "Hidden", "robots_directives": "noindex"},
            {"url": f"{u}/g", "title": "Other topic"},
        ],
    )
    sid = site["id"]
    await seed_embedded_chunk(sid, user_id, ids[f"{u}/c"], vector(1))
    await seed_embedded_chunk(sid, user_id, ids[f"{u}/d"], vector(1, 0.1))
    await seed_embedded_chunk(sid, user_id, ids[f"{u}/e"], vector(1))
    await seed_embedded_chunk(sid, user_id, ids[f"{u}/f"], vector(1))
    await seed_embedded_chunk(sid, user_id, ids[f"{u}/g"], vector(5))
    await seed_index_status(sid, user_id, ids[f"{u}/c"], "indexed")

    r = await client.get(f"{BASE}/duplicates")
    assert r.status_code == 200, r.text
    body = r.json()["data"]
    assert body["pagesChecked"] == 5
    assert body["pagesEmbedded"] == 3
    assert body["threshold"] == 0.95
    assert body["total"] == 2
    exact, near = body["rows"]

    assert exact["kind"] == "exact"
    assert exact["similarity"] == 1.0
    assert exact["titleSimilarity"] == 1.0
    assert exact["a"]["url"] == f"{u}/b"
    assert exact["a"]["canonical"] == "none"
    assert exact["b"]["canonical"] == "self"
    assert "indexState" not in exact["a"]

    assert near["kind"] == "near"
    assert near["similarity"] == pytest.approx(1 / (1.01**0.5), abs=1e-3)
    assert near["sameH1"] is True
    assert near["a"]["url"] == f"{u}/c"
    assert near["a"]["indexState"] == "indexed"
    assert near["b"]["url"] == f"{u}/d"
    assert "indexState" not in near["b"]

    r = await client.get(f"{BASE}/duplicates", params={"limit": 1})
    body = r.json()["data"]
    assert body["total"] == 2
    assert [p["kind"] for p in body["rows"]] == ["exact"]
