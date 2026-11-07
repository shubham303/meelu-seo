import asyncio
import uuid
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Literal

Decision = Literal["allow", "always", "full", "deny"]
QUEUE_LIMIT = 200


@dataclass
class PendingPermission:
    user_id: str
    tool: str
    future: asyncio.Future[str]


class UserHub:
    def __init__(self) -> None:
        self._listeners: dict[str, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)
        self._always: dict[str, set[str]] = defaultdict(set)
        self._full: set[str] = set()
        self._pending: dict[str, PendingPermission] = {}

    def subscribe(self, user_id: str) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(QUEUE_LIMIT)
        self._listeners[user_id].add(queue)
        return queue

    def unsubscribe(self, user_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._listeners[user_id].discard(queue)
        if not self._listeners[user_id]:
            self._listeners.pop(user_id, None)

    def publish(self, user_id: str, event: str, data: dict[str, Any]) -> None:
        for queue in list(self._listeners.get(user_id, ())):
            if not queue.full():
                queue.put_nowait({"event": event, "data": data})

    def granted(self, user_id: str, tool: str) -> bool:
        return user_id in self._full or tool in self._always.get(user_id, set())

    def ask(self, user_id: str, tool: str) -> tuple[str, asyncio.Future[str]]:
        request_id = str(uuid.uuid4())
        future: asyncio.Future[str] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = PendingPermission(user_id, tool, future)
        return request_id, future

    def answer(self, user_id: str, request_id: str, decision: Decision) -> bool:
        pending = self._pending.get(request_id)
        if pending is None or pending.user_id != user_id:
            return False
        del self._pending[request_id]
        if decision == "always":
            self._always[user_id].add(pending.tool)
        if decision == "full":
            self._full.add(user_id)
        if not pending.future.done():
            pending.future.set_result("deny" if decision == "deny" else "allow")
        return True

    def deny_pending(self, request_ids: set[str]) -> None:
        for request_id in list(request_ids):
            pending = self._pending.pop(request_id, None)
            if pending is not None and not pending.future.done():
                pending.future.set_result("deny")


hub = UserHub()
