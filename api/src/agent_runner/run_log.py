import asyncio
import contextlib
import json
from typing import Any

from src.agent_schedule.constants import EVENT_CHARS, RUN_EVENTS_MAX
from src.agent_schedule.schemas import RunEventDraft
from src.agent_schedule.service import agent_schedule_service
from src.core.database import unit_of_work
from src.core.logging import get_logger

log = get_logger()

FLUSH_SECONDS = 1.0
TOO_LONG = "This run went on longer than Meelu keeps, so the rest of it is not shown here."


def result_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text") or ""))
            elif isinstance(item, dict):
                parts.append(f"[{item.get('type') or 'content'}]")
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return json.dumps(content, default=str, ensure_ascii=False)


def input_text(value: Any) -> str:
    if not value:
        return ""
    return json.dumps(value, default=str, ensure_ascii=False, indent=2)


class RunLog:
    def __init__(self, run_id: str) -> None:
        self.run_id = run_id
        self.pending: list[RunEventDraft] = []
        self.next_seq: int | None = None
        self.kept = 0
        self.full = False
        self.step: str | None = None
        self.step_saved: str | None = None
        self.stopped = asyncio.Event()
        self.task: asyncio.Task[None] | None = None

    def add(self, kind: str, data: dict[str, Any]) -> None:
        if self.full:
            return
        if self.kept >= RUN_EVENTS_MAX - 1:
            self.full = True
            self.pending.append(RunEventDraft(kind="note", data={"text": TOO_LONG}))
            return
        self.pending.append(RunEventDraft.model_validate({"kind": kind, "data": data}))
        self.kept += 1

    def on_event(self, event: str, data: dict[str, Any]) -> None:
        if event == "text":
            self._text(str(data.get("text") or ""))
        elif event == "tool_call":
            name = str(data.get("name") or "")
            self.step = name or self.step
            self.add(
                "tool",
                {"id": data.get("id"), "name": name, "input": input_text(data.get("input"))},
            )
        elif event == "tool_result":
            self.add(
                "result",
                {
                    "id": data.get("id"),
                    "error": bool(data.get("error")),
                    "text": result_text(data.get("content")),
                },
            )
        elif event == "wrote":
            self.add("wrote", {"tool": str(data.get("tool") or "")})

    def _text(self, text: str) -> None:
        if not text:
            return
        last = self.pending[-1] if self.pending else None
        if (
            last is not None
            and last.kind == "text"
            and len(last.data["text"]) + len(text) <= EVENT_CHARS
        ):
            last.data["text"] += text
            return
        self.add("text", {"text": text})

    async def flush(self) -> None:
        step = self.step if self.step != self.step_saved else None
        if not self.pending and step is None:
            return
        batch, self.pending = self.pending, []
        try:
            async with unit_of_work() as db:
                if self.next_seq is None:
                    self.next_seq = await agent_schedule_service.last_event_seq(db, self.run_id) + 1
                await agent_schedule_service.record_events(
                    db, self.run_id, self.next_seq, batch, step
                )
        except Exception as exc:
            self.pending = batch + self.pending
            log.warning("agent_schedule.events_not_saved", run_id=self.run_id, error=str(exc))
            return
        self.next_seq += len(batch)
        if step is not None:
            self.step_saved = step

    async def keep_flushing(self) -> None:
        while not self.stopped.is_set():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self.stopped.wait(), FLUSH_SECONDS)
            await self.flush()

    def start(self) -> None:
        self.task = asyncio.create_task(self.keep_flushing())

    async def close(self) -> None:
        self.stopped.set()
        if self.task is not None:
            await self.task
        await self.flush()
