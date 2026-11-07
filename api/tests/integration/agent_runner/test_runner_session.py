import asyncio
import json
import socket
import threading
import time
from typing import Any

import mcp.types as mcp_types
import pytest
import uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route

from src.agent_runner import session as session_module
from src.agent_runner.catalog import catalog_tool
from src.agent_runner.hub import hub
from src.agent_runner.meelu_server import Upstream
from src.agent_runner.runner import stream_turn
from src.agent_runner.schemas import TurnRequest
from src.agent_runner.session import registry
from src.core.database import unit_of_work
from src.llm.own_keys import own_key_service
from src.llm.schemas import OwnKeyUpdateRequest, OwnModelResponse
from src.settings import settings
from tests.conftest import signup

REQUESTS: list[dict[str, Any]] = []


def sse(blocks: list[dict[str, Any]], stop: str) -> StreamingResponse:
    events: list[dict[str, Any]] = [
        {
            "type": "message_start",
            "message": {
                "id": "msg_fake",
                "type": "message",
                "role": "assistant",
                "model": "fake",
                "content": [],
                "stop_reason": None,
                "usage": {"input_tokens": 12, "output_tokens": 1},
            },
        }
    ]
    for i, b in enumerate(blocks):
        if b["type"] == "text":
            events.append(
                {
                    "type": "content_block_start",
                    "index": i,
                    "content_block": {"type": "text", "text": ""},
                }
            )
            events.append(
                {
                    "type": "content_block_delta",
                    "index": i,
                    "delta": {"type": "text_delta", "text": b["text"]},
                }
            )
        else:
            events.append(
                {
                    "type": "content_block_start",
                    "index": i,
                    "content_block": {
                        "type": "tool_use",
                        "id": b["id"],
                        "name": b["name"],
                        "input": {},
                    },
                }
            )
            events.append(
                {
                    "type": "content_block_delta",
                    "index": i,
                    "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])},
                }
            )
        events.append({"type": "content_block_stop", "index": i})
    events.append(
        {"type": "message_delta", "delta": {"stop_reason": stop}, "usage": {"output_tokens": 7}}
    )
    events.append({"type": "message_stop"})

    async def body():
        for e in events:
            yield f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode()

    return StreamingResponse(body(), media_type="text/event-stream")


def use(tool_id: str, name: str, args: dict[str, Any]) -> StreamingResponse:
    return sse([{"type": "tool_use", "id": tool_id, "name": name, "input": args}], "tool_use")


def say(text: str) -> StreamingResponse:
    return sse([{"type": "text", "text": text}], "end_turn")


async def messages(request):
    body = await request.json()
    tools = [t.get("name") for t in body.get("tools", [])]
    REQUESTS.append(
        {"tools": tools, "key": request.headers.get("x-api-key"), "system": body.get("system")}
    )
    if "mcp__desks__add_desk" not in tools:
        return say("ok")
    last = [m for m in body["messages"] if m.get("role") == "user"][-1]
    content = (
        last["content"]
        if isinstance(last["content"], list)
        else [{"type": "text", "text": last["content"]}]
    )
    done = {
        c.get("tool_use_id")
        for c in content
        if isinstance(c, dict) and c.get("type") == "tool_result"
    }
    texts = " ".join(
        c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"
    )
    if "second" in texts:
        return say("Again.")
    if not done:
        return use("toolu_add", "mcp__desks__add_desk", {"desk": "seo"})
    if "toolu_write" in done:
        return say("Saved the keyword.")
    if "toolu_read" in done:
        return use("toolu_write", "mcp__meelu__save_keyword", {"keyword": "shoes"})
    return use("toolu_read", "mcp__meelu__seo_read", {})


async def count(request):
    return JSONResponse({"input_tokens": 10})


@pytest.fixture(scope="module")
def fake_model():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    app = Starlette(
        routes=[
            Route("/v1/messages", messages, methods=["POST"]),
            Route("/v1/messages/count_tokens", count, methods=["POST"]),
        ]
    )
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(5)


CATALOG = [
    catalog_tool(
        {
            "name": name,
            "description": name,
            "inputSchema": {"type": "object", "properties": {}},
            "_meta": {"meelu/writes": writes, **({"meelu/desk": desk} if desk else {})},
        }
    )
    for name, writes, desk in (
        ("run_sql", False, None),
        ("seo_read", False, "seo"),
        ("backlinks_read", False, "backlinks"),
        ("save_note", True, None),
        ("save_keyword", True, "seo"),
    )
]


def fake_scope(desks: str) -> dict[str, Any]:
    loaded = "seo" in desks.split(",")
    return {
        "action": "ask-overview",
        "writes": ["save_note", *(["save_keyword"] if loaded else [])],
        "desk": "overview",
        "createToolName": None,
        "global": False,
        "allowAttachments": True,
        "limits": {},
        "providers": [],
        "localTools": [],
        "silentWrites": [],
        "loadedDesks": [],
        "desks": []
        if loaded
        else [{"name": "seo", "blurb": "Keywords", "brief": "The seo desk is loaded."}],
        "systemPrompt": "You are a test agent.",
    }


class FakeUpstream:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(self, name, arguments, read_timeout_seconds=None):
        self.calls.append((name, arguments))
        return mcp_types.CallToolResult(
            content=[mcp_types.TextContent(type="text", text=f"{name} ok")]
        )


async def test_turn_runs_on_the_sdk_with_desks_and_permissions(
    client, email, monkeypatch, tmp_path, fake_model
):
    await signup(client, email)
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "runner-sdk.example", "name": "SDK"}
    )
    site_id = r.json()["data"]["id"]

    monkeypatch.setattr(settings, "encryption_key", "test-encryption-key")
    monkeypatch.setattr(settings, "agent_runner_data_dir", tmp_path)
    monkeypatch.setattr(settings, "anthropic_base_url", fake_model)

    async def fake_models(provider, api_key):
        return [OwnModelResponse(id="claude-haiku-x", name="Haiku")]

    monkeypatch.setattr(own_key_service, "fetch_models", fake_models)
    async with unit_of_work() as db:
        await own_key_service.save(
            db, user_id, "anthropic", OwnKeyUpdateRequest(api_key="sk-ant-test-key-123456")
        )

    scopes: list[dict[str, Any]] = []

    async def fake_api(path, api_key, *, site_id=None, method="GET", params=None, body=None):
        assert path == "/agent/scope"
        scopes.append(dict(params or {}))
        return fake_scope((params or {}).get("desks", ""))

    async def fake_catalog(url, headers):
        assert headers["x-meelu-site"] == site_id
        return CATALOG

    upstream = FakeUpstream()

    async def fake_session(self):
        return upstream

    monkeypatch.setattr(session_module, "meelu_api", fake_api)
    monkeypatch.setattr(session_module, "agent_tool_catalog", fake_catalog)
    monkeypatch.setattr(Upstream, "session", fake_session)
    REQUESTS.clear()

    async def run(message: str, session_id: str | None) -> list[dict[str, Any]]:
        frames: list[dict[str, Any]] = []
        payload = TurnRequest(
            action="ask-overview",
            site_id=site_id,
            message=message,
            session_id=session_id,
            model="own:anthropic/claude-haiku-x",
        )
        async for raw in stream_turn(user_id, payload):
            text = raw.decode()
            if not text.startswith("data: "):
                continue
            item = json.loads(text[len("data: ") :])
            frames.append(item)
            if item["event"] == "permission":
                assert item["data"]["tool"] == "save_keyword"
                assert hub.answer(user_id, item["data"]["requestId"], "allow")
        return frames

    try:
        frames = await asyncio.wait_for(run("Find a keyword", None), 120)
        events = [f["event"] for f in frames]
        assert events[0] == "turn"
        assert "scope" in events and "session" in events and "permission" in events, [
            (f["event"], str(f["data"])[:150]) for f in frames
        ]
        done = frames[-1]
        assert done["event"] == "done", frames
        assert done["data"]["ok"] is True, done
        assert done["data"]["chargesCredits"] is False
        tools = [f["data"]["name"] for f in frames if f["event"] == "tool"]
        assert tools == ["add_desk", "seo_read", "save_keyword"]
        assert {"event": "wrote", "data": {"tool": "save_keyword"}} in [
            {"event": f["event"], "data": f["data"]} for f in frames
        ]
        text = "".join(f["data"]["text"] for f in frames if f["event"] == "text")
        assert "Saved the keyword." in text
        assert upstream.calls == [("seo_read", {}), ("save_keyword", {"keyword": "shoes"})]
        assert scopes[0] == {"action": "ask-overview"}
        assert scopes[1] == {"action": "ask-overview", "desks": "seo"}

        main_requests = [r for r in REQUESTS if "mcp__desks__add_desk" in r["tools"]]
        assert "mcp__meelu__seo_read" not in main_requests[0]["tools"]
        assert "mcp__meelu__backlinks_read" not in main_requests[0]["tools"]
        assert "mcp__meelu__seo_read" in main_requests[1]["tools"]
        assert all(r["key"] == "sk-ant-test-key-123456" for r in REQUESTS)
        assert not any(
            t in ("Bash", "Read", "Write", "WebFetch", "WebSearch")
            for t in main_requests[0]["tools"]
        )

        session_id = next(f["data"]["sessionId"] for f in frames if f["event"] == "session")
        live = registry.find(user_id, session_id)
        assert live is not None and live.client is not None
        assert registry.find("someone-else", session_id) is None

        second = await asyncio.wait_for(run("second question", session_id), 60)
        assert second[-1]["data"]["ok"] is True, second
        assert registry.find(user_id, session_id) is live
        assert "Again." in "".join(f["data"]["text"] for f in second if f["event"] == "text")

        await registry.close_all()
        assert registry.find(user_id, session_id) is None
        assert live.transcript_exists(session_id)
        resumed = await asyncio.wait_for(run("second question again", session_id), 60)
        assert resumed[-1]["data"]["ok"] is True, resumed
        revived = registry.find(user_id, session_id)
        assert revived is not None and revived is not live
    finally:
        await registry.close_all()


async def test_pinned_session_refuses_another_site(client, email, monkeypatch, tmp_path):
    await signup(client, email)
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    payload = TurnRequest(action="ask-overview", site_id="site_a", message="hi")
    live = session_module.LiveSession(user_id, payload)
    live.session_id = "sess-pinned"
    registry.register(live)
    try:
        frames = []
        other = TurnRequest(
            action="ask-overview", site_id="site_b", message="hi", session_id="sess-pinned"
        )
        async for raw in stream_turn(user_id, other):
            if raw.startswith(b"data: "):
                frames.append(json.loads(raw[6:]))
        assert frames[-1]["event"] == "done"
        assert frames[-1]["data"]["ok"] is False
        assert "pinned to another website" in frames[-1]["data"]["error"]
    finally:
        registry.forget(live)
