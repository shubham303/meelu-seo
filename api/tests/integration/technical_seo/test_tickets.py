from tests.integration.technical_seo.test_issues import audited

TICKETS = "/api/v1/site/technical-seo/tickets"


async def test_ticket_links_are_saved_listed_and_shown_on_groups(client, email):
    _, pages, _ = await audited(client, email)
    groups = (await client.get("/api/v1/site/technical-seo/groups")).json()["data"]
    kind = groups[0]["kind"]
    assert groups[0].get("ticketUrl") is None

    r = await client.put(
        TICKETS,
        json={"kind": kind, "url": "https://github.com/acme/site/issues/1", "app": "github"},
    )
    assert r.status_code == 200, r.text
    first = r.json()["data"]
    assert first["kind"] == kind
    assert first.get("pageId") is None

    r = await client.put(TICKETS, json={"kind": kind, "url": "https://linear.app/acme/issue/ACM-2"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["id"] == first["id"]
    assert r.json()["data"]["url"] == "https://linear.app/acme/issue/ACM-2"

    groups = (await client.get("/api/v1/site/technical-seo/groups")).json()["data"]
    by_kind = {g["kind"]: g for g in groups}
    assert by_kind[kind]["ticketUrl"] == "https://linear.app/acme/issue/ACM-2"

    page_url = next(iter(pages))
    r = await client.put(
        TICKETS,
        json={"kind": kind, "url": "https://github.com/acme/site/issues/3", "pageUrl": page_url},
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["pageUrl"] == page_url

    listed = (await client.get(TICKETS)).json()["data"]
    assert len(listed) == 2

    r = await client.put(TICKETS, json={"kind": kind, "url": "not a link"})
    assert r.status_code in (400, 422)

    r = await client.put(
        TICKETS,
        json={"kind": kind, "url": "https://github.com/a/b/issues/4", "pageUrl": "https://x.test/nope"},
    )
    assert r.status_code == 404

    r = await client.delete(f"{TICKETS}/{first['id']}")
    assert r.json()["data"] == {"id": first["id"], "deleted": True}
    r = await client.delete(f"{TICKETS}/{first['id']}")
    assert r.status_code == 404
