import pytest

from src.agent.context import AgentContext, require_site, reset_context, set_context
from src.credits.billing import account_billing_service
from tests.conftest import signup
from tests.integration.credits.test_site_billing import (
    add_site,
    make_due,
    set_balance,
    user_id_of,
)


async def pause(client):
    user_id = await user_id_of(client)
    await set_balance(user_id, 0)
    await make_due(user_id)
    await account_billing_service.sweep()


def assert_paused(r):
    assert r.status_code == 402, r.text
    assert r.json()["error"]["code"] == "site_disabled"


async def test_a_paused_account_can_still_be_seen_and_paid_for(client, email):
    await signup(client, email)
    site = await add_site(client)
    await pause(client)

    for path in (
        "/api/v1/credits",
        "/api/v1/credits/ledger",
        "/api/v1/credits/billing",
        "/api/v1/sites",
        "/api/v1/profile",
    ):
        r = await client.get(path)
        assert r.status_code == 200, f"{path} -> {r.status_code} {r.text}"

    r = await client.get(f"/api/v1/sites/{site['id']}")
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "disabled"

    r = await client.get("/api/v1/credits/billing")
    assert r.json()["data"]["status"] == "paused"


async def test_a_paused_website_still_reads_everything(client, email):
    await signup(client, email)
    site = await add_site(client)
    await pause(client)

    r = await client.get("/api/v1/site")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["id"] == site["id"]

    for path in (
        "/api/v1/stats",
        "/api/v1/site/pages",
        "/api/v1/notes",
        "/api/v1/content/pieces",
        "/api/v1/site/crawl-jobs",
    ):
        r = await client.get(path)
        assert r.status_code == 200, f"{path} -> {r.status_code} {r.text}"


async def test_a_paused_website_refuses_every_write(client, email):
    await signup(client, email)
    await add_site(client)
    await pause(client)

    assert_paused(await client.post("/api/v1/site/crawl-jobs", json={}))
    assert_paused(await client.post("/api/v1/notes", json={}))
    assert_paused(await client.patch("/api/v1/site", json={"name": "Renamed"}))


async def test_a_paused_website_can_still_cancel_its_crawls(client, email):
    await signup(client, email)
    await add_site(client)
    await pause(client)

    r = await client.patch("/api/v1/site/crawl-jobs/scj_missing0", json={"status": "cancelling"})
    assert r.status_code == 404, r.text


async def test_a_paused_website_keeps_its_data(client, email):
    await signup(client, email)
    site = await add_site(client)
    await pause(client)
    await account_billing_service.sweep()

    r = await client.get(f"/api/v1/sites/{site['id']}")
    assert r.status_code == 200, r.text
    r = await client.get("/api/v1/site/crawl-jobs")
    assert r.status_code == 200, r.text
    assert len(r.json()["data"]) == 1


async def test_a_paused_website_can_still_be_deleted_both_ways(client, email):
    await signup(client, email)
    await add_site(client, "one.com", "One")
    await pause(client)

    r = await client.delete("/api/v1/site")
    assert r.status_code == 200, r.text

    await set_balance(await user_id_of(client), 5)
    second = await add_site(client, "two.com", "Two")
    await pause(client)
    r = await client.delete(f"/api/v1/sites/{second['id']}")
    assert r.status_code == 200, r.text


async def test_every_website_in_the_account_is_gated_together(client, email):
    await signup(client, email)
    first = await add_site(client, "one.com", "One")
    second = await add_site(client, "two.com", "Two")
    await pause(client)

    for site in (first, second):
        headers = {"x-meelu-site": site["id"]}
        r = await client.get("/api/v1/site/pages", headers=headers)
        assert r.status_code == 200, r.text
        assert_paused(await client.post("/api/v1/site/crawl-jobs", json={}, headers=headers))


def test_agent_tools_refuse_a_disabled_site():
    ctx = AgentContext(
        user_id="user_x",
        site_id="site_x",
        site_domain="example.com",
        site_status="disabled",
        role="r",
        schema="s",
        api_key="k",
    )
    token = set_context(ctx)
    try:
        with pytest.raises(ValueError, match="credits"):
            require_site()
    finally:
        reset_context(token)


def test_paid_agent_tools_use_the_gate():
    from src.providers.seo_data import tools

    ctx = AgentContext(
        user_id="user_x",
        site_id="site_x",
        site_domain="example.com",
        site_status="disabled",
        role="r",
        schema="s",
        api_key="k",
    )
    token = set_context(ctx)
    try:
        with pytest.raises(ValueError, match="credits"):
            tools.caller()
    finally:
        reset_context(token)
