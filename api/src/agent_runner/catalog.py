import time
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

CATALOG_SECONDS = 60.0


@dataclass(frozen=True)
class CatalogTool:
    name: str
    desk: str | None
    provider: str | None
    writes: bool
    definition: dict[str, Any]


_catalogs: dict[str, tuple[float, list[CatalogTool]]] = {}


def catalog_tool(raw: dict[str, Any]) -> CatalogTool:
    meta = raw.get("_meta") or {}
    desk = meta.get("meelu/desk")
    provider = meta.get("meelu/provider")
    definition = {
        k: v
        for k, v in raw.items()
        if k in ("name", "title", "description", "inputSchema", "outputSchema", "annotations")
        and v is not None
    }
    definition["_meta"] = meta
    return CatalogTool(
        name=raw["name"],
        desk=desk if isinstance(desk, str) else None,
        provider=provider if isinstance(provider, str) else None,
        writes=meta.get("meelu/writes") is True,
        definition=definition,
    )


async def fetch_catalog(url: str, headers: dict[str, str]) -> list[CatalogTool]:
    tools: list[CatalogTool] = []
    async with (
        httpx.AsyncClient(headers=headers, timeout=httpx.Timeout(30.0, read=300.0)) as http,
        streamable_http_client(url, http_client=http) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        cursor: str | None = None
        while True:
            page = await session.list_tools(cursor=cursor)
            for t in page.tools:
                tools.append(catalog_tool(t.model_dump(by_alias=True, exclude_none=True)))
            cursor = page.nextCursor
            if not cursor:
                break
    return tools


async def agent_tool_catalog(url: str, headers: dict[str, str]) -> list[CatalogTool]:
    cached = _catalogs.get(url)
    if cached and time.monotonic() - cached[0] < CATALOG_SECONDS:
        return cached[1]
    tools = await fetch_catalog(url, headers)
    _catalogs[url] = (time.monotonic(), tools)
    return tools


def forget_tool_catalog(url: str) -> None:
    _catalogs.pop(url, None)


def allowed_tool_names(
    catalog: list[CatalogTool],
    desks: Iterable[str],
    writes: Iterable[str],
    providers: Iterable[str] = (),
) -> set[str]:
    loaded = set(desks)
    domains = set(providers)
    allowed = set(writes)
    for t in catalog:
        if t.writes:
            continue
        if t.provider is not None:
            if t.provider in domains:
                allowed.add(t.name)
            continue
        if t.desk is None or t.desk in loaded:
            allowed.add(t.name)
    return allowed
