import pytest

from src.backlinks.service import backlink_draft
from src.providers.registry import VendorResponse
from src.providers.seo_data.dataforseo import ENDPOINTS, DataForSeoAdapter
from src.providers.seo_data.service import seo_data
from tests.conftest import signup

BASE = "/api/v1/site/backlinks"


def envelope(result: dict) -> dict:
    return {
        "status_code": 20000,
        "cost": 0.01,
        "tasks": [{"status_code": 20000, "cost": 0.01, "result": [result]}],
    }


def link(domain_from: str, target: str, **overrides) -> dict:
    return {
        "type": "backlink",
        "domain_from": domain_from,
        "url_from": f"https://{domain_from}/espresso-guide",
        "url_to": f"https://{target}/",
        "anchor": "espresso machines",
        "item_type": "anchor",
        "dofollow": True,
        "attributes": None,
        "semantic_location": "article",
        "group_count": 1,
        "is_lost": False,
        "is_broken": False,
        "first_seen": "2025-04-01 08:00:00 +00:00",
        "last_seen": "2026-10-01 08:00:00 +00:00",
        "backlink_spam_score": 5,
        "domain_from_rank": 400,
        "page_from_rank": 200,
        "domain_from_is_ip": False,
        "domain_from_platform_type": ["blogs"],
        "domain_from_country": "GB",
        "page_from_title": "The best espresso machines",
        "page_from_language": "en",
        "page_from_status_code": 200,
        "page_from_external_links": 12,
        **overrides,
    }


BACKLINKS = {
    "rival.com": [
        link("blog.net", "rival.com"),
        link("news.org", "rival.com", domain_from_rank=700),
        link("already.org", "rival.com"),
        link("spammy.xyz", "rival.com", backlink_spam_score=80),
        link("other.io", "rival.com"),
    ],
    "other.io": [
        link("news.org", "other.io", domain_from_rank=700),
        link("paid.blog", "other.io", attributes=["sponsored"]),
    ],
    "example.com": [link("already.org", "example.com")],
}

RANKS = {"rival.com": 520, "other.io": 310}


class FakeDataForSeo(DataForSeoAdapter):
    def __init__(self):
        self.sent: list[dict] = []

    def configured(self) -> bool:
        return True

    async def send(self, query: dict) -> VendorResponse:
        self.sent.append(query)
        endpoint, task = query["endpoint"], query["task"]
        if endpoint == ENDPOINTS["backlinks"]:
            body = {"target": task["target"], "items": BACKLINKS.get(task["target"], [])}
        elif endpoint == ENDPOINTS["bulk_ranks"]:
            body = {"items": [{"target": t, "rank": RANKS.get(t, 0)} for t in task["targets"]]}
        elif endpoint == ENDPOINTS["bulk_spam_score"]:
            body = {"items": [{"target": t, "spam_score": 3} for t in task["targets"]]}
        else:
            raise AssertionError(endpoint)
        return VendorResponse(envelope(body), 10_000)


@pytest.fixture
def vendor(monkeypatch):
    fake = FakeDataForSeo()
    monkeypatch.setattr(seo_data, "adapters", [fake])
    return fake


async def make_site(client, email) -> None:
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "example.com", "name": "Example"}
    )
    assert r.status_code == 201, r.text


def sent_to(vendor, endpoint: str) -> list[str]:
    return [q["task"].get("target") for q in vendor.sent if q["endpoint"] == ENDPOINTS[endpoint]]


async def fetch(client, domains: list[str]) -> dict:
    r = await client.post(f"{BASE}/fetch", json={"domains": domains})
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def test_backlinks_are_fetched_for_the_domains_named_and_ours_once(client, email, vendor):
    await make_site(client, email)

    found = await fetch(client, ["rival.com", "example.com"])
    assert found["fetched"] == [
        {"domain": "rival.com", "backlinks": 4},
        {"domain": "example.com", "backlinks": 1},
    ]
    assert sorted(sent_to(vendor, "backlinks")) == ["example.com", "rival.com"]
    assert len(sent_to(vendor, "bulk_spam_score")) == 1

    found = await fetch(client, ["other.io"])
    assert found["fetched"] == [{"domain": "other.io", "backlinks": 1}]
    assert sorted(sent_to(vendor, "backlinks")) == ["example.com", "other.io", "rival.com"]

    targets = {t["domain"]: t for t in (await client.get(f"{BASE}/targets")).json()["data"]}
    assert {d: t["backlinks"] for d, t in targets.items()} == {
        "example.com": 1,
        "other.io": 1,
        "rival.com": 4,
    }
    assert targets["other.io"]["fetchedAt"] is not None


async def test_opportunities_are_links_to_other_domains_that_skip_us(client, email, vendor):
    await make_site(client, email)
    await fetch(client, ["rival.com", "other.io"])

    r = await client.get(f"{BASE}/opportunities")
    assert r.status_code == 200, r.text
    found = r.json()["data"]
    assert [o["domain"] for o in found] == ["news.org", "blog.net"]
    assert found[0]["linksTo"] == ["other.io", "rival.com"]
    assert found[0]["domainRank"] == 700
    assert found[0]["exampleUrl"].startswith("https://news.org/")
    assert r.json()["pagination"]["total"] == 2

    r = await client.post(
        f"{BASE}/opportunities/dismiss", json={"domains": ["blog.net", "nobody.com"]}
    )
    assert r.json()["data"] == {"dismissed": ["blog.net"], "notFound": ["nobody.com"]}
    r = await client.get(f"{BASE}/opportunities")
    assert [o["domain"] for o in r.json()["data"]] == ["news.org"]


async def test_removing_a_domain_drops_links_from_and_to_it(client, email, vendor):
    await make_site(client, email)
    await fetch(client, ["rival.com", "other.io"])

    r = await client.delete(f"{BASE}/domains/other.io")
    assert r.status_code == 200, r.text
    assert r.json()["data"] == {"domain": "other.io", "backlinksRemoved": 2}
    r = await client.get(f"{BASE}/opportunities")
    found = {o["domain"]: o["linksTo"] for o in r.json()["data"]}
    assert found == {"news.org": ["rival.com"], "blog.net": ["rival.com"]}

    r = await client.delete(f"{BASE}/domains/news.org")
    assert r.json()["data"]["backlinksRemoved"] == 1
    r = await client.get(f"{BASE}/opportunities")
    assert [o["domain"] for o in r.json()["data"]] == ["blog.net"]


async def test_our_own_backlinks_and_their_summary(client, email, vendor):
    await make_site(client, email)
    await fetch(client, ["rival.com"])

    r = await client.get(f"{BASE}/own")
    assert r.status_code == 200, r.text
    own = r.json()["data"]
    assert [b["backlinkingDomain"] for b in own] == ["already.org"]
    assert own[0]["anchor"] == "espresso machines"

    r = await client.get(f"{BASE}/summary")
    assert r.json()["data"] | {"fetchedAt": None} == {
        "domain": "example.com",
        "linkingSites": 1,
        "dofollowSites": 1,
        "medianDomainRank": 400,
        "pagesLinked": 1,
        "fetchedAt": None,
    }


async def test_added_sites_join_the_opportunities_first(client, email, vendor):
    await make_site(client, email)
    await fetch(client, ["rival.com", "other.io"])

    r = await client.post(
        f"{BASE}/prospects",
        json={"domain": "https://www.Coffee-Directory.com/list", "note": "Lists espresso shops"},
    )
    assert r.status_code == 201, r.text
    added = r.json()["data"]
    assert (added["domain"], added.get("pageUrl"), added["dismissed"]) == (
        "coffee-directory.com",
        None,
        False,
    )
    r = await client.post(
        f"{BASE}/prospects",
        json={"domain": "blog.net", "pageUrl": "https://blog.net/resources"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["data"]["pageUrl"] == "https://blog.net/resources"
    r = await client.post(f"{BASE}/prospects", json={"domain": "coffee-directory.com"})
    assert r.status_code == 409

    r = await client.get(f"{BASE}/opportunities")
    found = r.json()["data"]
    assert [(o["domain"], o["added"]) for o in found] == [
        ("blog.net", True),
        ("coffee-directory.com", True),
        ("news.org", False),
    ]
    assert found[0]["linksTo"] == ["rival.com"]
    assert found[0]["exampleUrl"].startswith("https://blog.net/espresso")
    assert found[1] == {
        "domain": "coffee-directory.com",
        "linksTo": [],
        "dofollow": False,
        "exampleUrl": "https://coffee-directory.com",
        "added": True,
        "note": "Lists espresso shops",
    }
    assert r.json()["pagination"]["total"] == 3

    r = await client.post(
        f"{BASE}/opportunities/dismiss", json={"domains": ["coffee-directory.com"]}
    )
    assert r.json()["data"]["dismissed"] == ["coffee-directory.com"]
    r = await client.get(f"{BASE}/opportunities")
    assert [o["domain"] for o in r.json()["data"]] == ["blog.net", "news.org"]


async def test_prospect_crud(client, email, vendor):
    await make_site(client, email)
    r = await client.post(f"{BASE}/prospects", json={"domain": "already.org"})
    prospect = r.json()["data"]

    r = await client.patch(f"{BASE}/prospects/{prospect['id']}", json={"note": "Wrote about us"})
    assert r.json()["data"]["note"] == "Wrote about us"
    r = await client.get(f"{BASE}/prospects/{prospect['id']}")
    assert r.json()["data"]["domain"] == "already.org"
    r = await client.get(f"{BASE}/prospects")
    assert [p["domain"] for p in r.json()["data"]] == ["already.org"]

    await fetch(client, ["rival.com"])
    r = await client.get(f"{BASE}/opportunities")
    assert "already.org" not in [o["domain"] for o in r.json()["data"]]

    r = await client.delete(f"{BASE}/prospects/{prospect['id']}")
    assert r.status_code == 204
    r = await client.get(f"{BASE}/prospects/{prospect['id']}")
    assert r.status_code == 404


async def test_domains_must_be_given(client, email, vendor):
    await make_site(client, email)
    r = await client.post(f"{BASE}/fetch", json={"domains": ["   "]})
    assert r.status_code == 400
    assert vendor.sent == []


def draft(**overrides):
    return backlink_draft(link("blog.net", "rival.com", **overrides), "rival.com", {}, set())


def test_spam_paid_and_weak_links_are_never_kept():
    assert draft() is not None
    for bad in (
        {"backlink_spam_score": None},
        {"backlink_spam_score": 45},
        {"page_from_external_links": 400},
        {"domain_from_is_ip": True},
        {"attributes": ["nofollow", "sponsored"]},
        {"url_from": "https://blog.net/write-for-us"},
        {"page_from_title": "Sponsored: our partners"},
        {"group_count": 60},
        {"domain_from_rank": 40},
        {"item_type": "redirect"},
        {"page_from_status_code": 404},
    ):
        assert draft(**bad) is None, bad
    assert draft(dofollow=False, attributes=["nofollow"]) is not None
    spammy_domain = backlink_draft(
        link("blog.net", "rival.com"), "rival.com", {"blog.net": 70}, set()
    )
    assert spammy_domain is None


async def test_opportunities_filter_to_one_linked_domain_of_any_kind(client, email, vendor):
    await make_site(client, email)
    await fetch(client, ["rival.com", "other.io"])

    r = await client.get(f"{BASE}/opportunities", params={"links_to": "other.io"})
    assert r.status_code == 200, r.text
    assert [o["domain"] for o in r.json()["data"]] == ["news.org"]
    assert r.json()["pagination"]["total"] == 1

    r = await client.get(f"{BASE}/opportunities", params={"links_to": "https://www.rival.com/"})
    assert [o["domain"] for o in r.json()["data"]] == ["news.org", "blog.net"]
