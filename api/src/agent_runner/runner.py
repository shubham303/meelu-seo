import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from src.agent_runner.hub import hub
from src.agent_runner.schemas import TurnRequest
from src.agent_runner.session import LiveSession, Turn, TurnError, new_turn_id, registry
from src.core.logging import get_logger

log = get_logger()

KEEPALIVE_SECONDS = 15.0
BILLING_MARKERS = ("billing_error", "402", "add credits", "below the $")


def blocked_by_billing(error: str | None) -> bool:
    lowered = (error or "").lower()
    return any(marker in lowered for marker in BILLING_MARKERS)


async def run_turn(user_id: str, payload: TurnRequest, turn: Turn) -> dict[str, Any]:
    session = registry.find(user_id, payload.session_id)
    if session is not None and session.site_id != payload.site_id:
        raise TurnError(
            "This task is pinned to another website. Start a new task on the website you are on."
        )
    if session is None:
        await registry.make_room(user_id)
        session = LiveSession(user_id, payload)
        if payload.session_id and session.transcript_exists(payload.session_id):
            session.session_id = payload.session_id
            registry.register(session)
        else:
            session.history = [h.model_dump() for h in payload.history or []] or None
    registry.track_turn(turn, session)
    try:
        return await session.send(payload, turn)
    finally:
        registry.end_turn(turn.turn_id)


def frame(data: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(data, default=str)}\n\n".encode()


async def stream_turn(user_id: str, payload: TurnRequest) -> AsyncIterator[bytes]:
    turn_id = new_turn_id()
    queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    def emit(event: str, data: dict[str, Any]) -> None:
        queue.put_nowait({"turnId": turn_id, "event": event, "data": data})

    turn = Turn(turn_id=turn_id, user_id=user_id, emit=emit)

    async def work() -> None:
        try:
            done = await run_turn(user_id, payload, turn)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if not isinstance(exc, TurnError):
                log.error("agent_runner.turn_failed", error=str(exc), action=payload.action)
            done = {
                "ok": False,
                "costUsd": 0,
                "tokens": turn.tokens,
                "inputTokens": turn.input_tokens,
                "outputTokens": turn.output_tokens,
                "error": str(exc) or "The agent run failed.",
            }
        if not done.get("ok") and blocked_by_billing(done.get("error")):
            hub.publish(user_id, "billing:blocked", {"message": done.get("error")})
        emit("done", done)
        queue.put_nowait(None)

    task = asyncio.create_task(work())
    yield frame({"turnId": turn_id, "event": "turn", "data": {"turnId": turn_id}})
    finished = False
    try:
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), KEEPALIVE_SECONDS)
            except TimeoutError:
                yield b": keepalive\n\n"
                continue
            if item is None:
                finished = True
                return
            yield frame(item)
    finally:
        if not finished:
            await registry.abort(user_id, turn_id)
            task.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)
