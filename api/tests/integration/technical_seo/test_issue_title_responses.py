from src.technical_seo.titles import ISSUE_TITLES
from tests.integration.technical_seo.test_issues import audited


async def test_groups_and_summary_carry_a_short_title(client, email):
    await audited(client, email)
    r = await client.post(
        "/api/v1/site/technical-seo/issues",
        json={"kind": "llms-missing", "issue": "There is no /llms.txt. It is a young convention."},
    )
    assert r.status_code == 201, r.text
    created = r.json()["data"]
    assert created["title"] == "No llms.txt file"
    assert created["issue"] == "There is no /llms.txt. It is a young convention."

    r = await client.get("/api/v1/site/technical-seo/groups", params={"state": "open"})
    groups = r.json()["data"]
    assert groups
    for g in groups:
        assert g["title"] == ISSUE_TITLES[g["kind"]]
        assert len(g["issue"]) > len(g["title"])

    r = await client.get("/api/v1/site/technical-seo/summary")
    summary = r.json()["data"]
    assert {i["kind"]: i["title"] for i in summary["openSiteIssues"]} == {
        "llms-missing": "No llms.txt file"
    }
    assert all(g["title"] == ISSUE_TITLES[g["kind"]] for g in summary["openPageIssues"])

    r = await client.get("/api/v1/site/technical-seo/issues")
    assert [i["title"] for i in r.json()["data"]] == ["No llms.txt file"]

    r = await client.get(f"/api/v1/site/technical-seo/issues/{created['id']}")
    assert r.json()["data"]["title"] == "No llms.txt file"

    r = await client.get("/api/v1/site/technical-seo/page-issues", params={"kind": "server-error"})
    page_issue = r.json()["data"][0]
    assert page_issue["title"] == "Page returns a server error"

    r = await client.get(f"/api/v1/site/technical-seo/page-issues/{page_issue['id']}")
    assert r.json()["data"]["title"] == "Page returns a server error"


async def test_a_custom_kind_gets_a_title_from_its_slug(client, email):
    await audited(client, email)
    r = await client.post(
        "/api/v1/site/technical-seo/issues",
        json={"kind": "pricing-page-noindexed", "issue": "The pricing page carries noindex."},
    )
    assert r.status_code == 201, r.text
    assert r.json()["data"]["title"] == "Pricing page noindexed"
