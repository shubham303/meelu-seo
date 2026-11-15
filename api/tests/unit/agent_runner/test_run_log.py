from types import SimpleNamespace
from typing import Any

from claude_agent_sdk import AssistantMessage, ToolResultBlock, ToolUseBlock, UserMessage

from src.agent_runner import run_log as run_log_module
from src.agent_runner.meelu_server import MEELU_SERVER
from src.agent_runner.run_log import TOO_LONG, RunLog, input_text, result_text
from src.agent_runner.schemas import TurnRequest
from src.agent_runner.session import Access, LiveSession, Turn
from src.agent_schedule.constants import EVENT_CHARS
from src.agent_schedule.service import clipped


def kinds(log: RunLog) -> list[str]:
    return [e.kind for e in log.pending]


def test_text_deltas_merge_into_one_event():
    log = RunLog("arun_x")
    for part in ["Looking ", "at your ", "pages."]:
        log.on_event("text", {"text": part})
    log.on_event("text", {"text": ""})
    assert kinds(log) == ["text"]
    assert log.pending[0].data == {"text": "Looking at your pages."}


def test_text_splits_when_one_event_is_full():
    log = RunLog("arun_x")
    log.on_event("text", {"text": "a" * (EVENT_CHARS - 2)})
    log.on_event("text", {"text": "bbb"})
    assert kinds(log) == ["text", "text"]
    assert log.pending[1].data["text"] == "bbb"


def test_tool_calls_and_results_are_shaped_and_set_the_step():
    log = RunLog("arun_x")
    log.on_event("tool", {"name": "run_sql"})
    log.on_event("tool_call", {"id": "t1", "name": "run_sql", "input": {"sql": "select 1"}})
    log.on_event(
        "tool_result",
        {
            "id": "t1",
            "error": False,
            "content": [{"type": "text", "text": "1 row"}, {"type": "image"}],
        },
    )
    log.on_event("wrote", {"tool": "save_seo_suggestion"})
    log.on_event("progress", {"tool": "x", "done": 1, "total": 2})
    log.on_event("text", {"text": "Done."})
    assert kinds(log) == ["tool", "result", "wrote", "text"]
    assert log.pending[0].data == {
        "id": "t1",
        "name": "run_sql",
        "input": input_text({"sql": "select 1"}),
    }
    assert log.pending[1].data == {"id": "t1", "error": False, "text": "1 row\n[image]"}
    assert log.pending[2].data == {"tool": "save_seo_suggestion"}
    assert log.step == "run_sql"


def test_result_text_handles_every_shape():
    assert result_text(None) == ""
    assert result_text("plain") == "plain"
    assert result_text([{"type": "text", "text": "a"}, "b"]) == "a\nb"
    assert result_text({"rows": 2}) == '{"rows": 2}'
    assert input_text({}) == ""


def test_a_run_stops_keeping_events_at_the_cap(monkeypatch):
    monkeypatch.setattr(run_log_module, "RUN_EVENTS_MAX", 4)
    log = RunLog("arun_x")
    for i in range(10):
        log.on_event("tool_call", {"id": f"t{i}", "name": "run_sql", "input": {}})
    assert kinds(log) == ["tool", "tool", "tool", "note"]
    assert log.pending[-1].data == {"text": TOO_LONG}


def test_clipped_caps_every_string():
    long = "x" * (EVENT_CHARS + 50)
    out = clipped({"text": long, "nested": [long, 3], "n": 1})
    assert len(out["text"]) == EVENT_CHARS and out["text"].endswith("…")
    assert len(out["nested"][0]) == EVENT_CHARS
    assert out["nested"][1] == 3 and out["n"] == 1


def handled(detailed: bool) -> list[tuple[str, dict[str, Any]]]:
    live = LiveSession("user_x", TurnRequest(action="ask-seo", site_id="site_x", message="go"))
    live.access = Access(allowed={"run_sql"}, writes=[])
    live.config = SimpleNamespace(scope={})
    seen: list[tuple[str, dict[str, Any]]] = []
    live.turn = Turn(
        turn_id="t", user_id="user_x", emit=lambda e, d: seen.append((e, d)), detailed=detailed
    )
    name = f"mcp__{MEELU_SERVER}__run_sql"
    live._handle(
        AssistantMessage(content=[ToolUseBlock(id="u1", name=name, input={"sql": "x"})], model="m")
    )
    live._handle(
        UserMessage(content=[ToolResultBlock(tool_use_id="u1", content="boom", is_error=True)])
    )
    return seen


def test_detailed_turns_emit_tool_inputs_and_results():
    assert handled(True) == [
        ("tool_call", {"id": "u1", "name": "run_sql", "input": {"sql": "x"}}),
        ("tool_result", {"id": "u1", "error": True, "content": "boom"}),
    ]


def test_chat_turns_do_not_emit_tool_details():
    assert handled(False) == []
