import asyncio

import pytest
from sqlalchemy import text

from src.core.database import unit_of_work
from src.credits.billing import account_billing_service
from tests.conftest import signup
from tests.integration.credits.test_site_billing import (
    add_site,
    balance_usd,
    make_due,
    make_operator,
    set_balance,
    site_day_lines,
    statuses,
    user_id_of,
)


async def test_a_user_cannot_grant_themselves_credits(client, email):
    await signup(client, email)
    before = await balance_usd(client)

    r = await client.post("/api/v1/credits/grant", json={"amountUsd": 1_000_000})
    assert r.status_code == 403, r.text
    assert await balance_usd(client) == pytest.approx(before)

    r = await client.post("/api/v1/credits/sweep")
    assert r.status_code == 403, r.text

    await make_operator(await user_id_of(client))
    r = await client.post("/api/v1/credits/grant", json={"amountUsd": 2})
    assert r.status_code == 200, r.text
    assert await balance_usd(client) == pytest.approx(before + 2)


async def test_re_adding_the_same_domain_the_same_day_is_not_charged_twice(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    start = await balance_usd(client)
    await add_site(client, "keep.com", "Keep")

    for _ in range(5):
        site = await add_site(client, "example.com", "Example")
        r = await client.delete(f"/api/v1/sites/{site['id']}")
        assert r.status_code == 200, r.text

    assert await balance_usd(client) == pytest.approx(start - 0.6)

    await add_site(client, "example.com", "Example")
    assert await balance_usd(client) == pytest.approx(start - 0.6)

    await make_due(user_id)
    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(start - 1.2)


async def test_re_adding_the_only_domain_the_same_day_is_not_charged_twice(client, email):
    await signup(client, email)
    start = await balance_usd(client)

    for _ in range(3):
        site = await add_site(client, "example.com", "Example")
        r = await client.delete(f"/api/v1/sites/{site['id']}")
        assert r.status_code == 200, r.text

    assert await balance_usd(client) == pytest.approx(start - 0.5)


async def test_deleting_a_website_refunds_nothing(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    start = await balance_usd(client)
    await add_site(client, "one.com", "One")
    second = await add_site(client, "two.com", "Two")

    r = await client.delete(f"/api/v1/sites/{second['id']}")
    assert r.status_code == 200, r.text
    assert await balance_usd(client) == pytest.approx(start - 0.6)

    r = await client.get("/api/v1/credits/ledger?page_size=50")
    assert all(e["deltaUsd"] <= 0 for e in r.json()["data"] if e["kind"] != "grant")

    await make_due(user_id)
    await account_billing_service.sweep()
    assert await balance_usd(client) == pytest.approx(start - 1.1)
    assert (await site_day_lines(client))[0] == ("1 website · one day", pytest.approx(-0.5))


async def test_a_deleted_website_keeps_its_ledger_line_naming_the_domain(client, email):
    await signup(client, email)
    await add_site(client, "one.com", "One")
    second = await add_site(client, "two.com", "Two")

    r = await client.delete(f"/api/v1/sites/{second['id']}")
    assert r.status_code == 200, r.text

    notes = [note for note, _ in await site_day_lines(client)]
    assert "two.com · added for the rest of today" in notes


async def test_a_site_billing_row_survives_its_site(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    site = await add_site(client, "example.com", "Example")
    await client.delete(f"/api/v1/sites/{site['id']}")

    async with unit_of_work() as db:
        row = await db.execute(
            text(
                "SELECT site_id, domain, charge_count FROM site_billing "
                "WHERE domain = 'example.com' AND user_id = :u"
            ),
            {"u": user_id},
        )
        kept = row.first()
    assert kept is not None
    assert kept.site_id is None
    assert kept.charge_count == 1


async def test_concurrent_sweeps_charge_an_account_once(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await add_site(client, "two.com", "Two")
    after_adding = await balance_usd(client)
    await make_due(user_id)

    await asyncio.gather(*(account_billing_service.sweep() for _ in range(4)))

    assert await balance_usd(client) == pytest.approx(after_adding - 0.6)
    assert [n for n, _ in await site_day_lines(client)].count("2 websites · one day") == 1


async def test_concurrent_adds_on_a_due_account_charge_the_day_once(client, email):
    await signup(client, email)
    user_id = await user_id_of(client)
    await add_site(client, "one.com", "One")
    await make_due(user_id)
    after_first = await balance_usd(client)

    responses = await asyncio.gather(
        client.post("/api/v1/sites", json={"markets": ["US"], "domain": "two.com", "name": "Two"}),
        account_billing_service.sweep(),
    )
    assert responses[0].status_code == 201, responses[0].text

    full_days = [n for n, _ in await site_day_lines(client) if n.endswith("one day")]
    assert len(full_days) == 2
    assert await balance_usd(client) == pytest.approx(after_first - 0.6)


async def test_paused_accounts_cannot_starve_the_sweep(client, email):
    await signup(client, f"broke-{email}")
    broke = await user_id_of(client)
    await add_site(client, "broke.com", "Broke")
    await set_balance(broke, 0)
    await make_due(broke, hours=2000)

    await signup(client, email)
    payer = await user_id_of(client)
    await add_site(client, "payer.com", "Payer")
    after_adding = await balance_usd(client)
    await make_due(payer, hours=1999)

    await account_billing_service.sweep(limit=1)

    assert await statuses(client) == {"payer.com": "active"}
    assert await balance_usd(client) == pytest.approx(after_adding - 0.5)
