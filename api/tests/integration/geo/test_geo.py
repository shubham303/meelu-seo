import asyncio
from datetime import UTC, datetime, timedelta

import psycopg
import pytest

from tests.conftest import TEST_URL, signup
from tests.integration.site_pages.conftest import save_page, site_owner

PG_URL = TEST_URL.replace("postgresql+psycopg://", "postgresql://")
DOMAIN = "geo.example.com"

STEPS_BODY = "Keyword cannibalization is when pages compete. Steps: open Search Console, filter the query, compare pages."
DEFINITION_BODY = "Keyword cannibalization is when two pages of one site compete for a query."
OTHER_BODY = "Our pricing starts at ten dollars."


def sql(statement, params=()):
    with psycopg.connect(PG_URL, autocommit=True) as conn:
        cur = conn.execute(statement, params)
        return cur.fetchall() if cur.description else None


@pytest.fixture
def llm(monkeypatch):
    from src.geo.prompts import COMPARE, JUDGE_PAGE, UNDERSTAND
    from src.providers.json_data_extractor.adapter import EXTRACT, JsonDataExtractorAdapter
    from src.providers.json_data_extractor.service import json_data_extractor
    from src.providers.registry import VendorResponse

    calls = []

    class FakeExtractor(JsonDataExtractorAdapter):
        id = "fake-extractor"
        name = "Fake extractor"
        capabilities = frozenset({EXTRACT})
        paid = False

        async def extract(self, instructions, data, schema):
            calls.append({"instructions": instructions, "data": data})
            if instructions == UNDERSTAND:
                result = {
                    "intent": "informational",
                    "points": ["what cannibalization is", "steps to find it"],
                }
            elif instructions == JUDGE_PAGE:
                body = data["page"]["body"]
                found = "Steps:" in body
                defined = "cannibalization" in body
                result = {
                    "points": [
                        {
                            "point": "what cannibalization is",
                            "status": "answers" if defined else "missing",
                            "evidence": "when pages compete" if defined else "",
                        },
                        {
                            "point": "steps to find it",
                            "status": "answers" if found else "missing",
                            "evidence": "filter the query" if found else "",
                        },
                    ]
                }
            elif instructions == COMPARE:
                result = {
                    "answers": [
                        {
                            "platform": a["platform"],
                            "covers": ["what cannibalization is"],
                            "misses": ["steps to find it"],
                        }
                        for a in data["answers"]
                    ],
                    "pageAdds": ["Search Console steps"],
                    "suggestion": f"Fake suggestion for {data['verdict']}.",
                }
            else:
                raise AssertionError("unexpected instructions")
            return VendorResponse({"model": "fake-model", "result": result}, 0)

    monkeypatch.setattr(json_data_extractor, "adapters", [FakeExtractor()])
    return calls


@pytest.fixture
def ai(monkeypatch):
    from src.providers.errors import ProviderRequestError
    from src.providers.seo_data.service import seo_data

    state = {"fail": set(), "calls": [], "cites": {}}

    async def ai_answer(caller, platform, question, country=None):
        state["calls"].append(platform)
        if platform in state["fail"]:
            raise ProviderRequestError("dataforseo", 502, f"{platform} is down", None)
        cited = state["cites"].get(platform) or (
            [f"https://www.{DOMAIN}/blog/cannibalization/?utm_source=chatgpt.com"]
            if platform == "chat_gpt"
            else ["https://other.example.org/x"]
        )
        return {
            "platform": platform,
            "text": f"{platform} says cannibalization is two pages competing.",
            "citations": [{"url": url, "title": "A source"} for url in cited],
            "model": "fake",
        }

    async def ai_overview(caller, question, location_code=None, language_code=None):
        state["calls"].append("ai_overview")
        return {"platform": "ai_overview", "shown": False, "text": "", "citations": []}

    monkeypatch.setattr(seo_data, "ai_answer", ai_answer)
    monkeypatch.setattr(seo_data, "ai_overview", ai_overview)
    return state


@pytest.fixture
def search(monkeypatch):
    from src.embed_worker.search.schemas import SearchHit, SearchResult
    from src.embed_worker.search.service import page_search_service

    found = {"pages": [], "reranked": None}

    async def search_from_query(db, site_id, query, **kwargs):
        hits = [
            SearchHit(
                page_id=p["id"],
                url=p["url"],
                title=p.get("title"),
                chunk_id=None,
                heading_path=None,
                snippet=None,
                score=1.0 - i / 10,
                similarity=0.9 - i / 100,
                keyword_rank=i + 1,
            )
            for i, p in enumerate(found["pages"])
        ]
        reranked = found["reranked"]
        if reranked is not None:
            by_id = {h.page_id: h for h in hits}
            hits = [by_id[p["id"]] for p in reranked]
        found["limit"] = kwargs.get("limit")
        return SearchResult(
            hits=hits[: kwargs.get("limit", 3)], mode="hybrid", reranked=reranked is not None
        )

    monkeypatch.setattr(page_search_service, "search_from_query", search_from_query)
    return found


async def prepare(client, email):
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": DOMAIN, "name": "Geo"}
    )
    assert r.status_code == 201, r.text
    site = r.json()["data"]
    client.headers["x-meelu-site"] = site["id"]
    return site


async def add_page(site, path, body, title=None):
    return await save_page(
        site,
        url=f"https://{DOMAIN}{path}",
        bodyText=body,
        title=title,
        contentHash=path,
    )


async def add_question(client, text):
    r = await client.post("/api/v1/geo/queries", json=[{"text": text}])
    assert r.status_code == 200, r.text
    r = await client.get("/api/v1/geo/queries")
    return next(q for q in r.json()["data"] if q["text"] == text)


async def gsc_position(site, path, position, impressions=100):
    from src.core.database import unit_of_work
    from src.seo.site_search.schemas import SearchRowsIngestRequest
    from src.seo.site_search.service import site_search_service

    day = (datetime.now(UTC).date() - timedelta(days=3)).isoformat()
    body = SearchRowsIngestRequest.model_validate(
        {
            "days": [
                {
                    "day": day,
                    "rows": [
                        {
                            "query": "keyword cannibalization",
                            "page": f"https://{DOMAIN}{path}/",
                            "device": "DESKTOP",
                            "country": "usa",
                            "clicks": 3,
                            "impressions": impressions,
                            "position": position,
                        }
                    ],
                    "pages": [
                        {
                            "page": f"https://{DOMAIN}{path}/",
                            "clicks": 3,
                            "impressions": impressions,
                            "position": position,
                        }
                    ],
                }
            ]
        }
    )
    async with unit_of_work() as db:
        owner = await site_owner(db, site["id"])
        await site_search_service.ingest_days(db, owner, site["id"], body)


async def run_check(client, query_id, reuse=False):
    r = await client.post(
        "/api/v1/geo/checks", json={"queryIds": [query_id], "reuseAnswers": reuse}
    )
    assert r.status_code == 200, r.text
    started = r.json()["data"]["started"]
    assert len(started) == 1
    check_id = started[0]["id"]
    for _ in range(300):
        r = await client.get(f"/api/v1/geo/checks/{check_id}")
        check = r.json()["data"]
        if check["status"] != "running":
            return check
        await asyncio.sleep(0.02)
    raise AssertionError("check never finished")


async def test_questions_are_saved_cleaned_and_edited(client, email):
    await prepare(client, email)

    r = await client.post(
        "/api/v1/geo/queries",
        json=[
            {"text": "  how do I   find keyword cannibalization "},
            {"text": "meelu pricing", "source": "suggested"},
        ],
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"] == {"inserted": 2, "updated": 0}

    r = await client.post("/api/v1/geo/queries", json=[{"text": "meelu pricing", "enabled": False}])
    assert r.json()["data"] == {"inserted": 0, "updated": 1}

    r = await client.get("/api/v1/geo/queries")
    rows = r.json()["data"]
    assert [q["text"] for q in rows] == ["how do I find keyword cannibalization", "meelu pricing"]
    assert rows[1]["enabled"] is False
    assert "latestCheck" not in rows[0]

    r = await client.patch(f"/api/v1/geo/queries/{rows[0]['id']}", json={"text": "meelu pricing"})
    assert r.status_code == 409, r.text
    r = await client.patch(
        f"/api/v1/geo/queries/{rows[0]['id']}", json={"text": "how to find cannibalization"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"]["text"] == "how to find cannibalization"

    r = await client.post("/api/v1/geo/queries", json=[{"text": "  "}])
    assert r.status_code == 400
    r = await client.post("/api/v1/geo/queries", json=[{"text": "x", "source": "robot"}])
    assert r.status_code == 400

    r = await client.delete(f"/api/v1/geo/queries/{rows[1]['id']}")
    assert r.status_code == 200, r.text
    r = await client.get(f"/api/v1/geo/queries/{rows[1]['id']}")
    assert r.status_code == 404


async def test_a_full_page_ranked_on_page_one_is_covered(client, email, llm, ai, search):
    site = await prepare(client, email)
    page = await add_page(site, "/blog/cannibalization", STEPS_BODY, "Cannibalization")
    other = await add_page(site, "/pricing", OTHER_BODY)
    search["pages"] = [other, page]
    await gsc_position(site, "/blog/cannibalization", 4.0)
    question = await add_question(client, "how do I find keyword cannibalization")

    check = await run_check(client, question["id"])

    assert check["status"] == "done", check
    assert check["intent"] == "informational"
    assert check["requiredPoints"] == ["what cannibalization is", "steps to find it"]
    assert check["verdict"] == "covered"
    assert check["pageId"] == page["id"]
    assert check["position"] == 4.0
    assert [p["pageId"] for p in check["pages"]] == [page["id"], other["id"]]
    assert check["pages"][0]["coverage"] == 1.0
    assert check["pages"][1]["coverage"] == 0.0
    assert check["pages"][0]["points"][1]["evidence"] == "filter the query"
    by_platform = {a["platform"]: a for a in check["aiAnswers"]}
    assert by_platform["chat_gpt"]["citedUs"] is True
    assert by_platform["chat_gpt"]["citedUrls"] == [f"https://www.{DOMAIN}/blog/cannibalization/"]
    assert check["pages"][0]["citedBy"] == ["chat_gpt"]
    assert check["pages"][0]["verdict"] == "covered"
    assert check["pages"][1]["verdict"] == "no_page"
    assert check["pages"][0]["source"] == "search"
    assert check["pages"][0]["reason"].startswith("Site search #2 of 2:")
    assert by_platform["claude"]["citedUs"] is False
    assert by_platform["ai_overview"]["shown"] is False
    assert by_platform["chat_gpt"]["misses"] == ["steps to find it"]
    assert check["pageAdds"] == ["Search Console steps"]
    assert check["suggestion"] == "Fake suggestion for covered."

    judged_bodies = [
        c["data"]["page"]["body"]
        for c in llm
        if "page" in c["data"]
        and c["data"]["page"]
        and "points" in c["data"]
        and "advice" not in c["data"]
    ]
    assert STEPS_BODY in judged_bodies

    r = await client.get("/api/v1/geo/summary")
    summary = r.json()["data"]
    assert summary["covered"] == 1
    assert summary["cited"] == 1
    assert summary["unchecked"] == 0


async def test_a_full_page_without_rank_is_low_rank(client, email, llm, ai, search):
    site = await prepare(client, email)
    page = await add_page(site, "/blog/cannibalization", STEPS_BODY)
    search["pages"] = [page]
    await gsc_position(site, "/blog/cannibalization", 18.5)
    question = await add_question(client, "how do I find keyword cannibalization")

    check = await run_check(client, question["id"])

    assert check["verdict"] == "low_rank"
    assert check["position"] == 18.5


async def test_a_page_missing_a_point_is_partial(client, email, llm, ai, search):
    site = await prepare(client, email)
    page = await add_page(site, "/blog/what-is-it", DEFINITION_BODY)
    search["pages"] = [page]
    await gsc_position(site, "/blog/what-is-it", 2.0)
    question = await add_question(client, "how do I find keyword cannibalization")

    check = await run_check(client, question["id"])

    assert check["verdict"] == "partial"
    assert check["pages"][0]["coverage"] == 0.5
    assert check["pages"][0]["points"][1] == {"point": "steps to find it", "status": "missing"}


async def test_no_matching_page_and_a_failed_platform(client, email, llm, ai, search):
    site = await prepare(client, email)
    search["pages"] = [await add_page(site, "/pricing", OTHER_BODY)]
    ai["fail"] = {"claude"}
    question = await add_question(client, "how do I find keyword cannibalization")

    check = await run_check(client, question["id"])

    assert check["status"] == "done", check
    assert check["verdict"] == "no_page"
    assert "pageId" not in check
    assert check["pageAdds"] == []
    claude = next(a for a in check["aiAnswers"] if a["platform"] == "claude")
    assert claude["shown"] is False
    assert "claude is down" in claude["error"]
    compare = next(c for c in llm if "advice" in c["data"])
    assert compare["data"]["page"] is None
    assert [a["platform"] for a in compare["data"]["answers"]] == ["chat_gpt"]


async def test_check_all_skips_fresh_disabled_and_running(client, email, llm, ai, search):
    await prepare(client, email)
    search["pages"] = []
    fresh = await add_question(client, "first question")
    stale = await add_question(client, "second question")
    off = await add_question(client, "third question")
    await client.patch(f"/api/v1/geo/queries/{off['id']}", json={"enabled": False})
    await run_check(client, fresh["id"])
    await run_check(client, stale["id"])
    sql(
        "update geo_check set started_at = now() - interval '8 days' where query_id = %s",
        (stale["id"],),
    )

    r = await client.post("/api/v1/geo/checks", json={})
    assert r.status_code == 200, r.text
    started = r.json()["data"]["started"]
    assert [c["queryId"] for c in started] == [stale["id"]]

    r = await client.post("/api/v1/geo/checks", json={"queryIds": [stale["id"]]})
    body = r.json()["data"]
    if body["started"]:
        assert body["alreadyRunning"] == 0
    else:
        assert body["alreadyRunning"] == 1

    r = await client.post("/api/v1/geo/checks", json={"queryIds": ["geq_missing"]})
    assert r.status_code == 404


async def test_check_history_and_timed_out_checks(client, email, llm, ai, search):
    await prepare(client, email)
    search["pages"] = []
    question = await add_question(client, "first question")
    done = await run_check(client, question["id"])

    r = await client.get(f"/api/v1/geo/queries/{question['id']}/checks")
    assert [c["id"] for c in r.json()["data"]] == [done["id"]]

    site_id = client.headers["x-meelu-site"]
    user_id = sql("select user_id from geo_query where id = %s", (question["id"],))[0][0]
    sql(
        "insert into geo_check (id, user_id, site_id, query_id, status, started_at) "
        "values ('gec_stuck', %s, %s, %s, 'running', now() - interval '1 hour')",
        (user_id, site_id, question["id"]),
    )
    r = await client.get("/api/v1/geo/checks/gec_stuck")
    assert r.json()["data"]["status"] == "error"

    r = await client.delete(f"/api/v1/geo/checks/{done['id']}")
    assert r.status_code == 200, r.text


async def test_stop_ends_running_checks(client, email, monkeypatch):
    from src.geo.check import geo_checker

    await prepare(client, email)
    question = await add_question(client, "first question")
    released = asyncio.Event()

    async def hang(caller, check_id):
        await released.wait()
        return {"verdict": "covered"}

    monkeypatch.setattr(geo_checker, "evaluate", hang)
    r = await client.post("/api/v1/geo/checks", json={"queryIds": [question["id"]]})
    check_id = r.json()["data"]["started"][0]["id"]

    r = await client.post("/api/v1/geo/checks/stop", json={})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["stopped"] == 1
    released.set()
    await asyncio.sleep(0.05)

    r = await client.get(f"/api/v1/geo/checks/{check_id}")
    check = r.json()["data"]
    assert check["status"] == "stopped"
    assert "verdict" not in check

    r = await client.get("/api/v1/geo/summary")
    assert r.json()["data"]["running"] == 0

    r = await client.post("/api/v1/geo/checks/stop", json={})
    assert r.json()["data"]["stopped"] == 0


def calls_to(llm, name):
    from src.geo import prompts

    return [c["data"] for c in llm if c["instructions"] == getattr(prompts, name)]


async def test_candidates_blend_search_and_rerank_order(client, email, llm, ai, search):
    site = await prepare(client, email)
    tool = await add_page(site, "/tools/similarity-checker", STEPS_BODY, "Similarity checker")
    post = await add_page(site, "/blog/post", DEFINITION_BODY)
    studies = await add_page(site, "/case-studies", OTHER_BODY)
    hub = await add_page(site, "/blog", OTHER_BODY)
    writing = await add_page(site, "/use-cases/writing", OTHER_BODY)
    detector = await add_page(site, "/tools/detector", OTHER_BODY)
    search["pages"] = [tool, post, studies, detector, writing, hub]
    search["reranked"] = [post, hub, tool, studies, writing, detector]
    question = await add_question(client, "text similarity checker")

    check = await run_check(client, question["id"])

    assert search["limit"] == 10
    judged = {p["pageId"]: p for p in check["pages"]}
    assert set(judged) == {post["id"], tool["id"], studies["id"]}
    assert judged[tool["id"]]["reason"] == (
        "Site search #2 of 6: meaning match 0.90, keyword rank 1, rerank #3."
    )
    assert check["pageId"] == tool["id"]


async def test_a_picked_page_is_always_judged_and_carries_the_verdict(
    client, email, llm, ai, search
):
    site = await prepare(client, email)
    picked = await add_page(site, "/tools/checker", DEFINITION_BODY, "Checker")
    pages = [await add_page(site, f"/p{i}", STEPS_BODY) for i in range(4)]
    search["pages"] = pages
    ai["cites"] = {
        "chat_gpt": [f"https://{DOMAIN}/tools/checker", f"https://{DOMAIN}/pricing#plans"],
        "claude": ["https://other.example.org/x"],
    }
    question = await add_question(client, "how do I find keyword cannibalization")

    r = await client.patch(f"/api/v1/geo/queries/{question['id']}", json={"pageId": "spg_nope"})
    assert r.status_code == 404
    r = await client.patch(f"/api/v1/geo/queries/{question['id']}", json={"pageId": picked["id"]})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["pageUrl"] == picked["url"]

    check = await run_check(client, question["id"])

    assert [p["pageId"] for p in check["pages"]] == [picked["id"]] + [p["id"] for p in pages[:3]]
    first = check["pages"][0]
    assert first["source"] == "picked"
    assert first["reason"] == "Picked by you for this question."
    assert first["verdict"] == "partial"
    assert first["citedBy"] == ["chat_gpt"]
    assert check["pageId"] == picked["id"]
    assert check["verdict"] == "partial"
    assert all(p["verdict"] == "low_rank" for p in check["pages"][1:])
    chat = next(a for a in check["aiAnswers"] if a["platform"] == "chat_gpt")
    assert chat["citedUrls"] == [f"https://{DOMAIN}/tools/checker", f"https://{DOMAIN}/pricing"]

    r = await client.patch(f"/api/v1/geo/queries/{question['id']}", json={"pageId": None})
    assert "pageId" not in r.json()["data"]


async def test_a_reused_check_repeats_no_vendor_or_unchanged_judge_calls(
    client, email, llm, ai, search
):
    site = await prepare(client, email)
    pages = [await add_page(site, f"/p{i}", STEPS_BODY) for i in range(3)]
    picked = await add_page(site, "/tools/checker", DEFINITION_BODY)
    search["pages"] = pages
    ai["fail"] = {"claude"}
    question = await add_question(client, "how do I find keyword cannibalization")
    first = await run_check(client, question["id"])
    assert set(ai["calls"]) == {"ai_overview", "chat_gpt", "claude"}

    await client.patch(f"/api/v1/geo/queries/{question['id']}", json={"pageId": picked["id"]})
    ai["calls"].clear()
    ai["fail"] = set()
    llm.clear()

    second = await run_check(client, question["id"], reuse=True)

    assert second["reusedFromId"] == first["id"]
    assert ai["calls"] == ["claude"]
    assert [c["page"]["url"] for c in calls_to(llm, "JUDGE_PAGE")] == [picked["url"]]
    assert calls_to(llm, "UNDERSTAND") == []
    assert second["requiredPoints"] == first["requiredPoints"]
    assert second["pageId"] == picked["id"]
    claude = next(a for a in second["aiAnswers"] if a["platform"] == "claude")
    assert claude["shown"] is True
    assert [a["platform"] for a in second["aiAnswers"]] == ["chat_gpt", "claude", "ai_overview"]

    sql(
        "update geo_check set ai_answers = jsonb_set(ai_answers, '{0,fetchedAt}', "
        "to_jsonb((now() - interval '8 days')::text)) where id = %s",
        (second["id"],),
    )
    ai["calls"].clear()
    third = await run_check(client, question["id"], reuse=True)
    assert "reusedFromId" not in third
    assert sorted(ai["calls"]) == ["ai_overview", "chat_gpt", "claude"]


async def test_the_agent_sets_a_question_page_and_rechecks(client, email, llm, ai, search):
    from src.agent.context import AgentContext, reset_context, set_context
    from src.geo.tools import geo_set_question_page

    site = await prepare(client, email)
    search["pages"] = [await add_page(site, "/p0", STEPS_BODY)]
    picked = await add_page(site, "/tools/checker", DEFINITION_BODY)
    question = await add_question(client, "how do I find keyword cannibalization")
    first = await run_check(client, question["id"])
    user_id = sql("select user_id from geo_query where id = %s", (question["id"],))[0][0]
    ai["calls"].clear()

    token = set_context(
        AgentContext(
            user_id=user_id,
            site_id=site["id"],
            site_domain=DOMAIN,
            role="",
            schema="",
            api_key="test",
        )
    )
    try:
        started = await geo_set_question_page(question["id"], picked["id"])
    finally:
        reset_context(token)

    assert started.started[0].reused_from_id == first["id"]
    for _ in range(300):
        check = (await client.get(f"/api/v1/geo/checks/{started.started[0].id}")).json()["data"]
        if check["status"] != "running":
            break
        await asyncio.sleep(0.02)
    assert check["pageId"] == picked["id"]
    assert ai["calls"] == []
    r = await client.get(f"/api/v1/geo/queries/{question['id']}")
    assert r.json()["data"]["pageId"] == picked["id"]


def test_geo_scopes_always_load_the_seo_desk():
    from src.agent_scope.lib import SiteRef
    from src.agent_scope.registry import AGENT_SCOPES
    from src.agent_scope.service import agent_scope_service

    site = SiteRef(id="site_geo_0001", name="Geo", domain=DOMAIN)
    for action in ("ask-geo", "geo-setup"):
        body = agent_scope_service.scope_response(action, AGENT_SCOPES[action], site).model_dump(
            by_alias=True
        )
        assert body["loadedDesks"] == ["seo"]
        assert "seo" not in [d["name"] for d in body["desks"]]
        assert "geo_check" in body["systemPrompt"]
        assert "site_search_daily" in body["systemPrompt"]
        assert body["providers"] == ["seo-data"]
    ask = agent_scope_service.scope_response("ask-geo", AGENT_SCOPES["ask-geo"], site).model_dump(
        by_alias=True
    )
    assert "geo_set_question_page" in ask["writes"]
    assert "site_pages" in ask["systemPrompt"]

    seo = agent_scope_service.scope_response("ask-seo", AGENT_SCOPES["ask-seo"], site).model_dump(
        by_alias=True
    )
    assert seo["loadedDesks"] == []
    assert "geo" in [d["name"] for d in seo["desks"]]


async def test_suggested_questions_wait_for_approval_and_discards_are_remembered(client, email):
    from src.agent.context import AgentContext, reset_context, set_context
    from src.geo.schemas import QuerySuggestItem
    from src.geo.tools import suggest_geo_queries

    site = await prepare(client, email)
    tracked = await add_question(client, "how do I find keyword cannibalization")
    user_id = sql("select user_id from geo_query where id = %s", (tracked["id"],))[0][0]
    token = set_context(
        AgentContext(
            user_id=user_id,
            site_id=site["id"],
            site_domain=DOMAIN,
            role="",
            schema="",
            api_key="test",
        )
    )
    try:
        saved = await suggest_geo_queries(
            [
                QuerySuggestItem(
                    text="best seo tool for saas", reason="The pricing page sells it."
                ),
                QuerySuggestItem(text="what is an ai cmo", reason="The home page uses the term."),
                QuerySuggestItem(
                    text="How do I find keyword CANNIBALIZATION", reason="Already tracked."
                ),
            ]
        )
    finally:
        reset_context(token)
    assert saved.added == 2
    assert saved.skipped == ["How do I find keyword CANNIBALIZATION"]

    r = await client.get("/api/v1/geo/queries")
    assert [q["text"] for q in r.json()["data"]] == ["how do I find keyword cannibalization"]
    r = await client.get("/api/v1/geo/queries?state=suggested")
    suggested = r.json()["data"]
    assert [(q["text"], q["reason"]) for q in suggested] == [
        ("best seo tool for saas", "The pricing page sells it."),
        ("what is an ai cmo", "The home page uses the term."),
    ]

    r = await client.post("/api/v1/geo/checks", json={"queryIds": [suggested[0]["id"]]})
    assert r.status_code == 409, r.text

    r = await client.patch(f"/api/v1/geo/queries/{suggested[0]['id']}", json={"state": "tracked"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["state"] == "tracked"
    r = await client.patch(f"/api/v1/geo/queries/{suggested[1]['id']}", json={"state": "discarded"})
    assert r.json()["data"]["state"] == "discarded"
    r = await client.patch(f"/api/v1/geo/queries/{suggested[1]['id']}", json={"state": "maybe"})
    assert r.status_code == 400

    r = await client.get("/api/v1/geo/queries")
    assert len(r.json()["data"]) == 2
    r = await client.get("/api/v1/geo/queries?state=discarded")
    assert [q["text"] for q in r.json()["data"]] == ["what is an ai cmo"]
    r = await client.get("/api/v1/geo/summary")
    assert r.json()["data"]["queries"] == 2

    token = set_context(
        AgentContext(
            user_id=user_id,
            site_id=site["id"],
            site_domain=DOMAIN,
            role="",
            schema="",
            api_key="test",
        )
    )
    try:
        again = await suggest_geo_queries(
            [QuerySuggestItem(text="What is an AI CMO", reason="Asked again.")]
        )
    finally:
        reset_context(token)
    assert again.added == 0

    r = await client.post("/api/v1/geo/queries", json=[{"text": "what is an ai cmo"}])
    assert r.json()["data"] == {"inserted": 0, "updated": 1}
    r = await client.get("/api/v1/geo/queries")
    assert "what is an ai cmo" in [q["text"] for q in r.json()["data"]]
