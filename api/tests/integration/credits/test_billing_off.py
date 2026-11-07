import pytest

from src.credits.billing import account_billing_service
from src.settings import settings
from tests.conftest import signup
from tests.integration.credits.test_site_billing import (
    add_site,
    balance_usd,
    billing_state,
    set_balance,
    site_day_lines,
    statuses,
    user_id_of,
)
from tests.integration.credits.test_vendor_charging import PaidAdapter, ThingFacade, fetch


@pytest.fixture
def billing_off(monkeypatch):
    monkeypatch.setattr(settings, "billing_enabled", False)


async def test_balance_reports_billing_off(client, email, billing_off):
    await signup(client, email)
    r = await client.get("/api/v1/credits")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["billingEnabled"] is False


async def test_websites_are_free_and_stay_active(client, email, billing_off):
    await signup(client, email)
    user_id = await user_id_of(client)
    await set_balance(user_id, 0)

    for i in range(3):
        site = await add_site(client, f"free{i}.com", f"Free {i}")
        assert site["status"] == "active"
    assert await balance_usd(client) == pytest.approx(0)
    assert await site_day_lines(client) == []
    assert (await billing_state(client)).get("nextChargeAt") is None

    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(0)
    assert set((await statuses(client)).values()) == {"active"}


async def test_paid_vendor_calls_run_on_an_empty_balance_and_charge_nothing(
    client, email, billing_off
):
    await signup(client, email)
    user_id = await user_id_of(client)
    await set_balance(user_id, 0)
    adapter = PaidAdapter()
    facade = ThingFacade([adapter])

    await fetch(facade, user_id, "a")

    assert adapter.calls == 1
    assert await balance_usd(client) == pytest.approx(0)
