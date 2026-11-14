from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny, ToolPermissionContext

from src.agent_runner.meelu_server import MEELU_SERVER
from src.agent_runner.review import REVIEW_SERVER
from src.agent_runner.schemas import TurnRequest
from src.agent_runner.session import Access, LiveSession, registry

WRITES = ["save_seo_suggestion", "delete_seo_suggestion", "review_link_suggestions"]


def session(
    auto_allow: set[str] | None,
    auto_limits: dict[str, tuple[str, frozenset[str]]] | None = None,
) -> LiveSession:
    live = LiveSession(
        "user_x",
        TurnRequest(action="ask-seo", site_id="site_x", message="go"),
        auto_allow=auto_allow,
        auto_limits=auto_limits,
    )
    live.access = Access(
        allowed={"run_sql", "save_seo_suggestion", "delete_seo_suggestion"},
        writes=["save_seo_suggestion", "delete_seo_suggestion"],
    )
    live._review_tools = {"review_link_suggestions"}
    return live


async def decide(live: LiveSession, name: str, tool_input: dict | None = None):
    return await live.can_use_tool(name, tool_input or {}, ToolPermissionContext())


def meelu(name: str) -> str:
    return f"mcp__{MEELU_SERVER}__{name}"


async def test_auto_allow_allows_reads_and_listed_writes():
    live = session({"save_seo_suggestion"})
    assert isinstance(await decide(live, meelu("run_sql")), PermissionResultAllow)
    assert isinstance(await decide(live, meelu("save_seo_suggestion")), PermissionResultAllow)


async def test_auto_allow_denies_other_writes_without_asking():
    live = session({"save_seo_suggestion"})
    denied = await decide(live, meelu("delete_seo_suggestion"))
    assert isinstance(denied, PermissionResultDeny)
    assert "nobody can approve" in denied.message
    review = await decide(live, f"mcp__{REVIEW_SERVER}__review_link_suggestions")
    assert isinstance(review, PermissionResultDeny)


async def test_auto_allow_covers_review_tools_it_lists():
    live = session({"review_link_suggestions"})
    allowed = await decide(live, f"mcp__{REVIEW_SERVER}__review_link_suggestions")
    assert isinstance(allowed, PermissionResultAllow)


async def test_auto_allow_keeps_out_of_scope_tools_denied():
    live = session({"save_seo_suggestion"})
    assert isinstance(await decide(live, "Bash"), PermissionResultDeny)


async def test_without_auto_allow_behaviour_is_unchanged():
    live = session(None)
    assert live.turn is None
    assert isinstance(await decide(live, meelu("delete_seo_suggestion")), PermissionResultAllow)
    assert isinstance(await decide(live, meelu("run_sql")), PermissionResultAllow)


async def test_auto_limits_allow_a_write_only_for_the_listed_inputs():
    live = session(
        {"save_seo_suggestion", "delete_seo_suggestion"},
        {"delete_seo_suggestion": ("suggestion_id", frozenset({"sug_1"}))},
    )
    allowed = await decide(live, meelu("delete_seo_suggestion"), {"suggestion_id": "sug_1"})
    assert isinstance(allowed, PermissionResultAllow)
    for other in ({"suggestion_id": "sug_2"}, {}, {"suggestion_id": ["sug_1"]}):
        denied = await decide(live, meelu("delete_seo_suggestion"), other)
        assert isinstance(denied, PermissionResultDeny)


def test_background_sessions_are_never_found_or_evicted_for_chat():
    live = session({"save_seo_suggestion"})
    live.session_id = "sess_bg"
    registry.register(live)
    try:
        assert registry.find("user_x", "sess_bg") is None
    finally:
        registry.forget(live)
