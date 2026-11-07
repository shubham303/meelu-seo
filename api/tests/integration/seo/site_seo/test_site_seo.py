import pytest

from src.providers.registry import VendorResponse
from src.providers.seo_data.dataforseo import ENDPOINTS, DataForSeoAdapter
from src.providers.seo_data.service import seo_data
from tests.conftest import signup

BASE = "/api/v1/site/seo"


def envelope(result: dict) -> dict:
    return {
        "status_code": 20000,
        "cost": 0.01,
        "tasks": [{"status_code": 20000, "cost": 0.01, "result": [result]}],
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
        if endpoint != ENDPOINTS["bulk_ranks"]:
            raise AssertionError(endpoint)
        body = {"items": [{"target": t, "rank": RANKS.get(t, 0)} for t in task["targets"]]}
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


async def test_adding_a_competitor_saves_its_rank(client, email, vendor):
    await make_site(client, email)

    r = await client.post(
        f"{BASE}/competitors", json={"domains": ["https://www.Rival.com/pricing", "example.com"]}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["added"] == ["rival.com"]
    assert r.json()["data"]["unchanged"] == ["example.com"]

    r = await client.post(f"{BASE}/competitors", json={"domains": ["other.io", "rival.com"]})
    assert r.json()["data"]["added"] == ["other.io"]
    rows = {c["domain"]: c for c in (await client.get(f"{BASE}/competitors")).json()["data"]}
    assert rows["rival.com"]["domainRank"] == 520


async def test_removing_a_competitor(client, email, vendor):
    await make_site(client, email)
    await client.post(f"{BASE}/competitors", json={"domains": ["rival.com", "other.io"]})
    rows = {c["domain"]: c for c in (await client.get(f"{BASE}/competitors")).json()["data"]}

    r = await client.delete(f"{BASE}/competitors/{rows['other.io']['id']}")
    assert r.status_code == 204
    rows = (await client.get(f"{BASE}/competitors")).json()["data"]
    assert [c["domain"] for c in rows] == ["rival.com"]
    r = await client.delete(f"{BASE}/competitors/scmp_missing")
    assert r.status_code == 404


async def test_domains_must_be_given(client, email, vendor):
    await make_site(client, email)
    r = await client.post(f"{BASE}/competitors", json={"domains": ["   "]})
    assert r.status_code == 400
    assert vendor.sent == []
