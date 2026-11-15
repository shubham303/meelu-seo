from datetime import UTC, datetime, timedelta

from src.agent_runner.background import CLOSING, PREAMBLE, run_message, summary_of
from src.agent_schedule.checks import (
    CHECKS,
    QUESTION_IMPRESSIONS,
    QUESTION_LIMIT,
    group_by_page,
    is_question,
    pick_questions,
    skeleton_edges,
)
from src.agent_schedule.constants import ACCOUNT_INPUTS, DESKS, NEEDS
from src.agent_schedule.definitions import SEED, SEO_WRITES
from src.agent_schedule.rules import due, missing_needs, needs_reason, should_queue
from src.agent_schedule.schemas import DefinitionRecord, RunRecord
from src.agent_schedule.waiting.inputs import READY
from src.agent_schedule.waiting.reasons import (
    WAITS_FOR,
    held_status,
    waiting_input,
    waits_for,
    wanted,
)
from src.agent_scope.registry import AGENT_SCOPES, desk_addition
from src.subscription.plans import FREE_PLAN, PLANS_BY_KEY

PAID = PLANS_BY_KEY["pro"]

NOW = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)


def definition(**overrides) -> DefinitionRecord:
    values = {
        "id": "agdef_x",
        "key": "striking-distance",
        "desk": "seo",
        "name": "Striking distance",
        "job": "job",
        "action": "ask-seo",
        "check": "striking_distance",
        "prompt": "prompt",
        "every_days": 3,
        "enabled": True,
        "version": 1,
        "model": None,
        "writes": ["save_seo_suggestion"],
        "needs": ["search_console"],
        "desks": ["seo"],
        "providers": [],
        "web": False,
        "created_at": NOW,
        "updated_at": NOW,
    }
    return DefinitionRecord(**{**values, **overrides})


def run(status: str, finished_at: datetime | None) -> RunRecord:
    return RunRecord(
        id="arun_x",
        site_id="site_x",
        agent_key="striking-distance",
        definition_version=1,
        status=status,
        skip_reason=None,
        summary=None,
        step=None,
        started_at=None,
        finished_at=finished_at,
        heartbeat_at=None,
        tokens_in=0,
        tokens_out=0,
        error=None,
        created_at=finished_at or NOW,
        updated_at=finished_at or NOW,
    )


def test_never_run_is_due():
    assert due(3, None, NOW)
    assert should_queue(definition(), True, PAID, None, NOW, None)


def test_due_after_every_days():
    assert due(3, run("done", NOW - timedelta(days=3, minutes=1)), NOW)
    assert due(3, run("skipped", NOW - timedelta(days=4)), NOW)


def test_not_due_inside_the_window():
    assert not due(3, run("done", NOW - timedelta(days=2, hours=23)), NOW)
    assert not should_queue(
        definition(), True, PAID, run("failed", NOW - timedelta(hours=1)), NOW, None
    )


def test_not_due_while_queued_or_running():
    assert not due(1, run("queued", None), NOW)
    assert not due(1, run("running", None), NOW)


def test_desk_off_or_agent_disabled_never_queues():
    assert not should_queue(definition(), False, PAID, None, NOW, None)
    assert not should_queue(definition(enabled=False), True, PAID, None, NOW, None)


def test_free_owner_queues_only_agents_without_a_model():
    assert not should_queue(definition(), True, FREE_PLAN, None, NOW, None)
    assert not should_queue(definition(desk="technical-seo"), True, FREE_PLAN, None, NOW, None)
    assert should_queue(definition(prompt=""), True, FREE_PLAN, None, NOW, None)
    assert should_queue(definition(prompt=""), True, PAID, None, NOW, None)


def test_a_newer_crawl_makes_only_model_free_agents_due_again():
    last = run("done", NOW - timedelta(hours=2))
    crawled = NOW - timedelta(hours=1)
    assert should_queue(definition(prompt=""), True, FREE_PLAN, last, NOW, crawled)
    assert not should_queue(definition(), True, PAID, last, NOW, crawled)
    assert not should_queue(
        definition(prompt=""), True, FREE_PLAN, last, NOW, NOW - timedelta(hours=3)
    )


def test_only_the_site_audit_runs_without_a_model():
    assert [d.key for d in SEED if not d.prompt.strip()] == ["site-audit"]


def test_needs_missing():
    assert missing_needs(["search_console", "analytics"], {"analytics"}) == ["search_console"]
    assert missing_needs(["search_console"], {"search_console", "social"}) == []
    assert needs_reason(["search_console", "analytics"]) == "needs_search_console"


def test_seed_is_consistent():
    keys = [d.key for d in SEED]
    assert len(keys) == len(set(keys)) == 27
    for d in SEED:
        assert d.desk in DESKS
        assert d.check in CHECKS
        assert set(d.needs) <= set(NEEDS)
        assert d.every_days >= 1
        assert d.action in AGENT_SCOPES
        assert AGENT_SCOPES[d.action].desk == d.desk


def test_seed_prompts_name_only_scope_writes():
    for d in SEED:
        if not d.prompt:
            assert d.writes == []
            continue
        scope = AGENT_SCOPES[d.action]
        allowed = {
            *scope.write_names,
            *scope.local_tools,
            *(w for desk in scope.loaded_desks for w in desk_addition(desk).write_names),
        }
        assert set(d.writes) <= allowed, (d.key, set(d.writes) - allowed)
        for write in d.writes:
            if write != "review_link_suggestions":
                assert write in d.prompt, (d.key, write)


def test_run_message_and_summary():
    message = run_message("Do the job.", "- a finding")
    assert message.startswith(PREAMBLE)
    assert "## What the check found\n- a finding" in message
    assert message.endswith(CLOSING)
    assert summary_of("Saved two.\n\nSummary: Saved 2 suggestions about pricing pages.") == (
        "Saved 2 suggestions about pricing pages."
    )
    assert summary_of("I looked. Nothing was worth saving.") == "Nothing was worth saving."
    assert summary_of("") is None


LINK_AGENTS = {
    "internal-links": ("orphan_pages", 7, "propose_links_from_table"),
    "unlinked-mentions": ("unlinked_mentions", 7, "propose_unlinked_mentions"),
    "money-page-links": ("money_links", 14, "propose_links_from_table"),
    "new-page-links": ("new_pages", 7, "propose_links_from_table"),
    "site-skeleton": ("site_skeleton", 30, "propose_hierarchy_links"),
    "link-cleanup": ("link_cleanup", 30, "propose_link_removals"),
    "pillar-pages": ("pillar_pages", 30, "propose_pillar_pages"),
}


def test_internal_links_agents_are_seeded():
    seeded = {d.key: d for d in SEED if d.desk == "internal-links"}
    assert set(seeded) == set(LINK_AGENTS)
    for key, (check, every_days, generator) in LINK_AGENTS.items():
        d = seeded[key]
        assert d.action == "ask-internal-links"
        assert d.check == check
        assert d.every_days == every_days
        assert d.needs == []
        assert generator in d.writes
        assert "start_structure_job" in d.writes and "finish_structure_job" in d.writes
        review = "review_pillar_suggestions" if key == "pillar-pages" else "review_link_suggestions"
        assert review in d.writes
        assert review in d.prompt


def page(pid: str, path: str, page_type: str | None) -> dict:
    return {"id": pid, "url": f"https://shop.com{path}", "page_type": page_type}


def test_skeleton_edges_follow_the_url_structure():
    pages = [
        page("home", "/", "money"),
        page("contact", "/contact", "utility"),
        page("blog", "/blog", "hub"),
        page("guides", "/blog/guides", "hub"),
        page("lone", "/shop/hub", "hub"),
    ]
    edges = skeleton_edges(pages)
    assert set(edges) == {
        ("home", "contact"),
        ("contact", "home"),
        ("blog", "guides"),
        ("guides", "blog"),
    }
    assert skeleton_edges([page("blog", "/blog", "hub")]) == {}


def test_every_agent_declares_its_own_desk_first():
    for d in SEED:
        assert d.desks and d.desks[0] == d.desk, d.key


def test_question_searches_match_the_question_words():
    for query in (
        "how to fix a leaky tap",
        "What is a pricing page",
        "WHY does my site rank low",
        "which crm is best",
        "who makes the best kettle",
        "when to repot a plant",
        "where to buy oak flooring",
        "  how   much does it cost",
        "is oak better than pine",
        "does seo still work",
    ):
        assert is_question(query), query
    for query in (
        "pricing tool",
        "best crm how to",
        "however good",
        "whatever works",
        "showhow",
        "how",
        "what's new",
        "can opener",
        "do it yourself kit",
    ):
        assert not is_question(query), query


def asked(query: str, imp: int, page: str = "https://shop.com/a") -> dict:
    return {"query": query, "imp": imp, "clk": 1, "pos": 7.0, "page": page}


def test_pick_questions_keeps_real_non_brand_questions_by_impressions():
    found = [
        asked("how to use a kettle", QUESTION_IMPRESSIONS),
        asked("what is shopco", 500),
        asked("pricing tool", 900),
        asked("why is tea bitter", QUESTION_IMPRESSIONS - 1),
        asked("which kettle is best", 300),
    ]
    picked = pick_questions(found, ["shopco"])
    assert [r["query"] for r in picked] == ["which kettle is best", "how to use a kettle"]
    many = [asked(f"how to brew {i}", 100 + i) for i in range(QUESTION_LIMIT + 5)]
    top = pick_questions(many, [])
    assert len(top) == QUESTION_LIMIT
    assert top[0]["query"] == f"how to brew {QUESTION_LIMIT + 4}"


def test_questions_group_under_the_page_google_shows():
    picked = [
        asked("how to descale a kettle", 300, "https://shop.com/kettles"),
        asked("what is limescale", 250, "https://shop.com/blog/limescale"),
        asked("why does my kettle click", 100, "https://shop.com/kettles"),
    ]
    groups = group_by_page(picked)
    assert [page for page, _ in groups] == [
        "https://shop.com/kettles",
        "https://shop.com/blog/limescale",
    ]
    assert [r["query"] for r in groups[0][1]] == [
        "how to descale a kettle",
        "why does my kettle click",
    ]


def test_question_gaps_agent_is_seeded():
    d = next(d for d in SEED if d.key == "question-gaps")
    assert (d.desk, d.desks, d.action, d.check) == ("seo", ["seo"], "ask-seo", "question_gaps")
    assert d.needs == ["search_console"]
    assert d.every_days == 14
    assert d.writes == SEO_WRITES


def held(status: str, reason: str, finished_at: datetime) -> RunRecord:
    return run(status, finished_at).model_copy(update={"skip_reason": reason})


def test_every_waiting_reason_names_an_input_it_can_check():
    for reason, awaited in WAITS_FOR.items():
        assert awaited in READY or awaited in ACCOUNT_INPUTS, reason
    for need in NEEDS:
        assert waits_for(needs_reason([need])) == need


def test_nothing_new_and_other_quiet_skips_do_not_wait():
    for reason in ("nothing_new", "competitors_full", "no_question_searches", None):
        assert waits_for(reason) is None
        assert held_status(reason) == "skipped"
    assert held_status("needs_competitors") == "waiting"
    assert held_status("no_credits") == "waiting"
    assert waiting_input(run("done", NOW)) is None
    assert waiting_input(run("failed", NOW)) is None
    assert waiting_input(held("skipped", "needs_competitors", NOW)) is None
    assert waiting_input(held("waiting", "needs_competitors", NOW)) == "competitors"
    assert waiting_input(held("waiting", "no_credits", NOW)) == "credits"


def test_wanted_adds_the_awaited_input_to_the_needs():
    assert wanted(["search_console", "analytics"], "needs_analytics") == {
        "search_console",
        "analytics",
    }
    assert wanted(["analytics"], "no_signup_event") == {"analytics", "key_events"}
    assert wanted([], "no_page_types") == {"page_types"}


def test_a_waiting_run_is_never_due_on_cadence():
    for age in (timedelta(minutes=5), timedelta(days=400)):
        waiting = held("waiting", "needs_competitors", NOW - age)
        assert not due(30, waiting, NOW)
        assert not should_queue(definition(), True, PAID, waiting, NOW, None)


def test_a_quiet_skip_keeps_its_cadence():
    assert not due(30, held("skipped", "nothing_new", NOW - timedelta(minutes=5)), NOW)
    assert due(30, held("skipped", "nothing_new", NOW - timedelta(days=30)), NOW)
    assert not due(30, run("done", NOW - timedelta(minutes=5)), NOW)
