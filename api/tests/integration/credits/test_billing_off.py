import pytest

from src.settings import settings
from tests.conftest import signup
from tests.integration.credits.test_site_billing import (
    add_site,
    balance_usd,
    set_balance,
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


async def test_a_site_is_free_and_stays_active(client, email, billing_off):
    await signup(client, email)
    user_id = await user_id_of(client)
    await set_balance(user_id, 0)

    site = await add_site(client)
    assert site["status"] == "active"
    assert await balance_usd(client) == pytest.approx(0)

    r = await client.get(f"/api/v1/credits/sites/{site['id']}")
    assert r.json()["data"]["chargeCount"] == 0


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

