from datetime import UTC, datetime, timedelta

from src.agent_runner.background import CLOSING, PREAMBLE, run_message, summary_of
from src.agent_schedule.checks import CHECKS, skeleton_edges
from src.agent_schedule.constants import DESKS, NEEDS
from src.agent_schedule.definitions import SEED
from src.agent_schedule.schemas import DefinitionRecord, RunRecord
from src.agent_schedule.service import due, missing_needs, needs_reason, should_queue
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
    assert len(keys) == len(set(keys)) == 26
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
