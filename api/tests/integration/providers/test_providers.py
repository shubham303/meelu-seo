from datetime import timedelta

import pytest

from src.providers.errors import NoCreditsError, ProviderRequestError
from src.providers.registry import Caller, ProviderAdapter, ProviderFacade, VendorResponse
from src.providers.seo_data.adapter import DEFAULT_LOCALE
from src.providers.seo_data.service import seo_data
from tests.conftest import signup
from tests.integration.plan_helpers import set_balance, used_micros


class FlakyAdapter(ProviderAdapter):
    id = "flaky"
    name = "Flaky"
    capabilities = frozenset({"thing.get"})

    def __init__(self):
        self.calls = 0

    async def get(self, key):
        self.calls += 1
        raise ProviderRequestError(self.id, 503, "flaky down")


class StableAdapter(ProviderAdapter):
    id = "stable"
    name = "Stable"
    capabilities = frozenset({"thing.get"})

    def __init__(self, cost=250_000):
        self.calls = 0
        self.cost = cost

    async def get(self, key):
        self.calls += 1
        return VendorResponse({"key": key, "n": self.calls}, self.cost)


class ThingFacade(ProviderFacade):
    domain = "things"
    label = "things"

    async def get(self, caller, key):
        return await self.fetch(
            caller,
            "thing.get",
            lambda _: {"key": key},
            lambda a: a.get(key),
            timedelta(hours=1),
        )


async def user_id_of(client, email):
    await signup(client, email)
    return (await client.get("/api/auth/me")).json()["data"]["id"]


async def test_facade_falls_back_caches_and_counts_usage(client, email):
    user_id = await user_id_of(client, email)
    flaky, stable = FlakyAdapter(), StableAdapter()
    facade = ThingFacade([flaky, stable])
    caller = Caller(user_id=user_id)

    first = await facade.get(caller, "a")
    second = await facade.get(caller, "a")
    assert first == second == {"key": "a", "n": 1}
    assert flaky.calls == 1 and stable.calls == 1

    assert await used_micros(client) == 250_000

    r = await client.get("/api/v1/providers/calls?domain=things")
    calls = r.json()["data"]
    assert [c["cacheHit"] for c in calls] == [True, False]
    assert calls[1]["provider"] == "stable"
    assert calls[1]["vendorCostMicros"] == 250_000


async def test_facade_refuses_without_credits(client, email):
    user_id = await user_id_of(client, email)
    stable = StableAdapter()
    facade = ThingFacade([stable])
    caller = Caller(user_id=user_id)
    await set_balance(user_id, 0)
    with pytest.raises(NoCreditsError, match="no credits left"):
        await facade.get(caller, "b")
    assert stable.calls == 0


async def test_raises_when_every_adapter_fails(client, email):
    user_id = await user_id_of(client, email)
    facade = ThingFacade([FlakyAdapter()])
    with pytest.raises(ProviderRequestError):
        await facade.get(Caller(user_id=user_id), "c")
    r = await client.get("/api/v1/providers/calls?domain=things")
    assert r.json()["data"][0]["status"] == "error"


async def test_status_lists_every_domain(client, email):
    await signup(client, email)
    r = await client.get("/api/v1/providers/status")
    domains = {d["domain"]: d for d in r.json()["data"]}
    assert set(domains) == {
        "seo-data",
        "json-data-extractor",
        "web-search",
    }
    assert domains["web-search"]["adapters"][0]["id"] == "parallel"
    assert domains["seo-data"]["adapters"][0]["id"] == "dataforseo"


async def test_seo_tool_shapes_without_vendor(client, email):
    user_id = await user_id_of(client, email)
    caller = Caller(user_id=user_id)
    assert await seo_data.keyword_overview(caller, [], DEFAULT_LOCALE) == []
