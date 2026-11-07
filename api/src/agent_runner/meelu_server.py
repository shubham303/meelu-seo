import asyncio
import contextlib
import functools
from collections.abc import Awaitable, Callable, Iterable
from datetime import timedelta
from typing import Any

import httpx
import mcp.types as types
from claude_agent_sdk import McpSdkServerConfig
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.server.lowlevel import NotificationOptions, Server

from src.agent_runner.catalog import CatalogTool
from src.core.logging import get_logger

log = get_logger()

MEELU_SERVER = "meelu"
CALL_TIMEOUT = timedelta(minutes=30)
RELIST_WAIT_SECONDS = 3.0

Notify = Callable[[str], Awaitable[None]]


class Upstream:
    def __init__(self, url: str, headers: dict[str, str]) -> None:
        self.url = url
        self.headers = headers
        self._session: ClientSession | None = None
        self._owner: asyncio.Task | None = None
        self._ready: asyncio.Future[ClientSession] | None = None
        self._stop: asyncio.Event | None = None
        self._lock = asyncio.Lock()

    async def session(self) -> ClientSession:
        async with self._lock:
            if self._session is not None and self._owner is not None and not self._owner.done():
                return self._session
            loop = asyncio.get_running_loop()
            self._ready = loop.create_future()
            self._stop = asyncio.Event()
            self._owner = asyncio.create_task(self._hold(self._ready, self._stop))
            self._session = await self._ready
            return self._session

    async def _hold(self, ready: asyncio.Future[ClientSession], stop: asyncio.Event) -> None:
        try:
            async with (
                httpx.AsyncClient(
                    headers=self.headers, timeout=httpx.Timeout(30.0, read=CALL_TIMEOUT.seconds)
                ) as http,
                streamable_http_client(self.url, http_client=http) as (read, write, _),
                ClientSession(read, write) as session,
            ):
                await session.initialize()
                ready.set_result(session)
                await stop.wait()
        except BaseException as exc:
            if not ready.done():
                ready.set_exception(exc if isinstance(exc, Exception) else RuntimeError(str(exc)))
            if not isinstance(exc, (Exception, asyncio.CancelledError)):
                raise

    def drop(self) -> None:
        if self._stop is not None:
            self._stop.set()
        self._session = None
        self._owner = None


class MeeluProxy:
    def __init__(
        self,
        url: str,
        headers: dict[str, str],
        catalog: list[CatalogTool],
        visible: Iterable[str],
    ) -> None:
        self.catalog = catalog
        self.shown: set[str] = set(visible)
        self.upstream = Upstream(url, headers)
        self.notify: Notify | None = None
        self._relisted: list[asyncio.Event] = []
        self.server = self._build()

    def _tools(self) -> list[types.Tool]:
        listed = []
        for t in self.catalog:
            if t.name not in self.shown:
                continue
            meta = {**t.definition.get("_meta", {}), "anthropic/alwaysLoad": True}
            listed.append(types.Tool.model_validate({**t.definition, "_meta": meta}))
        return listed

    def _build(self) -> Server:
        server: Server = Server(MEELU_SERVER, version="1.0.0")

        @server.list_tools()
        async def list_tools() -> list[types.Tool]:
            waiting, self._relisted = self._relisted, []
            for event in waiting:
                event.set()
            return self._tools()

        @server.call_tool(validate_input=False)
        async def call_tool(name: str, arguments: dict[str, Any]) -> types.CallToolResult:
            if name not in self.shown:
                return _error(f"{name} is not in this task.")
            try:
                upstream = await self.upstream.session()
                return await upstream.call_tool(
                    name, arguments or {}, read_timeout_seconds=CALL_TIMEOUT
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.upstream.drop()
                log.warning("agent_runner.tool_failed", tool=name, error=str(exc))
                return _error(f"The agent server failed on {name}: {exc}")

        original = server.create_initialization_options
        server.create_initialization_options = functools.partial(
            original, notification_options=NotificationOptions(tools_changed=True)
        )
        return server

    @property
    def config(self) -> McpSdkServerConfig:
        return McpSdkServerConfig(type="sdk", name=MEELU_SERVER, instance=self.server)

    async def show(self, names: Iterable[str]) -> None:
        self.shown = set(names)
        if self.notify is None:
            return
        seen = asyncio.Event()
        self._relisted.append(seen)
        with contextlib.suppress(Exception):
            await self.notify(MEELU_SERVER)
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(seen.wait(), RELIST_WAIT_SECONDS)

    def close(self) -> None:
        self.upstream.drop()


def _error(text: str) -> types.CallToolResult:
    return types.CallToolResult(isError=True, content=[types.TextContent(type="text", text=text)])
