import asyncio
import base64
import contextlib
import hashlib
import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    ToolPermissionContext,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    create_sdk_mcp_server,
    project_key_for_directory,
    tool,
)

from src.agent_runner import prompts
from src.agent_runner.api_client import meelu_api
from src.agent_runner.catalog import (
    CatalogTool,
    agent_tool_catalog,
    allowed_tool_names,
    forget_tool_catalog,
)
from src.agent_runner.hub import hub
from src.agent_runner.llm import ResolvedLlm, llm_env, messages_judge, resolve_llm
from src.agent_runner.meelu_server import MEELU_SERVER, MeeluProxy
from src.agent_runner.review import REVIEW_SERVER, ReviewContext, review_server
from src.agent_runner.schemas import TurnRequest
from src.agent_runner.service import runner_key_service
from src.agent_runner.web_page import READ_WEB_PAGE, WEB_PAGE_SERVER, web_page_server
from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.settings import settings

log = get_logger()

SILENT_TOOLS = frozenset({"run_sql"})
NO_WEB_DESKS = frozenset({"internal-links"})
STRUCTURE_DESK = "internal-links"
LINK_REVIEW_TOOL = "review_link_suggestions"
WEB_SEARCH = "web_search"
WEB_SEARCH_DOMAIN = "web-search"
OUTSIDE_TEXT_DESKS = frozenset({"email", "cms", "crm", "docs", "community", "issues"})
READER_MAX_TURNS = 40
PERMISSION_WAIT_SECONDS = 30 * 60
JUDGE_SYSTEM = "You answer with one JSON object and nothing else."
IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/gif", "image/webp"})
BUILTIN_TOOLS = ["Agent", "Task"]
BACKGROUND_SHARED_READS = frozenset({"run_sql"})
BLOCKED_BUILTINS = [
    "Bash",
    "BashOutput",
    "KillShell",
    "Read",
    "Write",
    "Edit",
    "MultiEdit",
    "NotebookEdit",
    "Glob",
    "Grep",
    "LS",
    "WebFetch",
    "WebSearch",
    "TodoWrite",
    "Skill",
    "SlashCommand",
    "ExitPlanMode",
    "EnterWorktree",
    "ExitWorktree",
    "Monitor",
]
MCP_PREFIX = re.compile(r"^mcp__[\w-]+?__")


def short_name(full: str) -> str:
    return MCP_PREFIX.sub("", full)


def count_tokens(usage: dict[str, Any] | None) -> int:
    if not isinstance(usage, dict):
        return 0
    return sum(
        int(usage.get(k) or 0)
        for k in (
            "input_tokens",
            "output_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        )
    )


def token_breakdown(usage: dict[str, Any] | None) -> tuple[int, int]:
    if not isinstance(usage, dict):
        return 0, 0
    inputs = sum(
        int(usage.get(k) or 0)
        for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    return inputs, int(usage.get("output_tokens") or 0)


def file_blocks(files: list[dict[str, str]] | None) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for f in files or []:
        kind = f.get("type", "")
        if kind in IMAGE_TYPES:
            blocks.append(
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": kind, "data": f["data"]},
                }
            )
        elif kind == "application/pdf":
            blocks.append(
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": f["data"],
                    },
                }
            )
        else:
            text = base64.b64decode(f.get("data", "")).decode("utf-8", errors="replace")
            blocks.append(
                {
                    "type": "text",
                    "text": f'<attached_file name="{f.get("name", "")}">\n{text}\n</attached_file>',
                }
            )
    return blocks


def user_message(
    message: str,
    form: dict[str, Any] | None,
    files: list[dict[str, str]] | None,
    history: list[dict[str, str]] | None,
) -> dict[str, Any]:
    text = prompts.earlier_turns(history) + prompts.form_prompt(message.strip(), form)
    attachments = file_blocks(files)
    return {
        "type": "user",
        "message": {
            "role": "user",
            "content": text if not attachments else [*attachments, {"type": "text", "text": text}],
        },
        "parent_tool_use_id": None,
    }


class TurnError(Exception):
    def __init__(self, message: str, turn: "Turn | None" = None) -> None:
        super().__init__(message)
        self.turn = turn


@dataclass
class Turn:
    turn_id: str
    user_id: str
    emit: Callable[[str, dict[str, Any]], None]
    tool_names: dict[str, str] = field(default_factory=dict)
    text_sent: bool = False
    tokens: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    permissions: set[str] = field(default_factory=set)
    result: asyncio.Future[ResultMessage] | None = None
    detailed: bool = False


@dataclass
class Access:
    allowed: set[str] = field(default_factory=set)
    writes: list[str] = field(default_factory=list)
    silent_writes: set[str] = field(default_factory=set)


@dataclass
class SessionConfig:
    scope: dict[str, Any]
    llm: ResolvedLlm
    writes: list[str]
    read_only: bool
    system_prompt: str
    mcp_servers: dict[str, Any]
    agents: dict[str, AgentDefinition]
    scope_event: dict[str, Any]


def user_dir(user_id: str) -> Path:
    digest = hashlib.sha256(user_id.encode("utf-8")).hexdigest()[:24]
    return settings.agent_runner_data_dir / "users" / digest


def desk_access(
    catalog: list[CatalogTool],
    desks: list[str],
    writes: list[str],
    providers: list[str],
    silent: list[str] | None,
) -> Access:
    return Access(
        allowed=allowed_tool_names(catalog, [d for d in desks if d], writes, providers),
        writes=list(writes),
        silent_writes=set(silent or []),
    )


def background_tools(catalog: list[CatalogTool], allowed: set[str], writes: list[str]) -> set[str]:
    shared = {t.name for t in catalog if t.desk is None and t.provider is None and not t.writes}
    return {n for n in allowed if n in writes or n not in shared or n in BACKGROUND_SHARED_READS}


def providers_for(scope_providers: list[str] | None, read_only: bool, with_web: bool) -> list[str]:
    return [
        *([] if read_only else (scope_providers or [])),
        *([WEB_SEARCH_DOMAIN] if with_web else []),
    ]


class LiveSession:
    def __init__(
        self,
        user_id: str,
        payload: TurnRequest,
        auto_allow: set[str] | None = None,
        auto_limits: dict[str, tuple[str, frozenset[str]]] | None = None,
        agent_key: str | None = None,
        extra_writes: list[str] | None = None,
        model: str | None = None,
    ) -> None:
        self.user_id = user_id
        self.agent_key = agent_key
        self.extra_writes = extra_writes or []
        self.auto_allow = auto_allow
        self.auto_limits = auto_limits or {}
        self.action = payload.action
        self.site_id = payload.site_id
        self.params = payload.params or {}
        self.model = model
        self.desks: list[str] = []
        self.narrowed = False
        self.access = Access()
        self.proxy: MeeluProxy | None = None
        self.approved_jobs: set[str] = set()
        self.session_id: str | None = None
        self.history: list[dict[str, str]] | None = None
        self.client: ClaudeSDKClient | None = None
        self.config: SessionConfig | None = None
        self.turn: Turn | None = None
        self.pump_task: asyncio.Task | None = None
        self.idle_handle: asyncio.TimerHandle | None = None
        self.closed = False
        self.last_used = time.monotonic()
        self._review_tools: set[str] = set()
        self._web_enabled = False
        self._desks_enabled = False
        self._loaded_desks: list[str] = []
        self.home = user_dir(user_id)
        self.cwd = self.home / "tasks" / (self.site_id or "workspace")

    @property
    def busy(self) -> bool:
        return self.turn is not None

    def transcript_exists(self, session_id: str) -> bool:
        projects = self.home / "home" / ".claude" / "projects"
        return (projects / project_key_for_directory(self.cwd) / f"{session_id}.jsonl").exists()

    async def _fetch_scope(self, api_key: str) -> dict[str, Any]:
        if self.agent_key:
            return await meelu_api(
                "/agent/scope", api_key, site_id=self.site_id, params={"agent": self.agent_key}
            )
        query = {"action": self.action, **self.params}
        if self.desks:
            query["desks"] = ",".join(self.desks)
        return await meelu_api("/agent/scope", api_key, site_id=self.site_id, params=query)

    async def build_config(self) -> SessionConfig:
        async with unit_of_work() as db:
            api_key = await runner_key_service.workspace_key(db, self.user_id)
            llm = await resolve_llm(db, self.user_id, api_key, self.model, "agent", self.site_id)
        scope = await self._fetch_scope(api_key)
        meelu_headers = {
            "x-api-key": api_key,
            **({"x-meelu-site": self.site_id} if self.site_id else {}),
        }
        mcp_url = settings.agent_runner_mcp_url
        catalog = await agent_tool_catalog(mcp_url, meelu_headers)

        background = self.agent_key is not None
        writes: list[str] = list(dict.fromkeys([*(scope.get("writes") or []), *self.extra_writes]))
        missing = [w for w in writes if not any(t.name == w for t in catalog)]
        if missing:
            forget_tool_catalog(mcp_url)
            raise TurnError(
                f"The agent server does not register {', '.join(missing)}, which the {self.action} task "
                "writes with. Rebuild and restart the agent server so it serves the current tools."
            )
        read_only = not writes
        desk = scope.get("desk") or ""
        with_web = bool(scope["web"]) if background else desk not in NO_WEB_DESKS
        local_tools: list[str] = list(scope.get("localTools") or [])
        runs_link_pipeline = not read_only and LINK_REVIEW_TOOL in local_tools
        loaded_desks = [desk, *(scope.get("loadedDesks") or [])]
        self.access = desk_access(
            catalog,
            [*loaded_desks, *self.desks],
            writes,
            providers_for(scope.get("providers"), read_only, with_web),
            scope.get("silentWrites"),
        )
        if background:
            self.access.allowed = background_tools(catalog, self.access.allowed, writes)
        if self.proxy is not None:
            self.proxy.close()
        proxy = MeeluProxy(mcp_url, meelu_headers, catalog, self.access.allowed)
        self.proxy = proxy
        read_tools = [
            f"mcp__{MEELU_SERVER}__{n}" for n in sorted(self.access.allowed) if n not in writes
        ]
        vendor_tools = [
            t.name for t in catalog if t.provider is not None and t.name in self.access.allowed
        ]
        offers: list[dict[str, Any]] = list(scope.get("desks") or [])

        async def refresh_desks() -> None:
            merged = await self._fetch_scope(api_key)
            self.access = desk_access(
                catalog,
                [*loaded_desks, *self.desks],
                list(merged.get("writes") or []),
                providers_for(merged.get("providers"), read_only, with_web),
                merged.get("silentWrites"),
            )
            await proxy.show(self.access.allowed)

        async def on_add(name: str) -> str:
            if name in self.desks:
                return f"The {name} desk is already loaded."
            offer = next((d for d in offers if d.get("name") == name), None)
            self.desks.append(name)
            await refresh_desks()
            brief = (offer or {}).get("brief") or f"The {name} desk is loaded."
            if name != STRUCTURE_DESK:
                return brief
            return brief + (
                prompts.STRUCTURE_PROMPT if runs_link_pipeline else prompts.STRUCTURE_ELSEWHERE
            )

        async def on_remove(name: str) -> str:
            if name not in self.desks:
                return f"The {name} desk is not loaded."
            self.desks.remove(name)
            await refresh_desks()
            self.narrowed = True
            return prompts.DESK_LOADED_UNLOAD.format(desk=name)

        desk_names = list(
            dict.fromkeys([*(d["name"] for d in offers if d.get("name")), *self.desks])
        )
        desks_server = None if background else self._desks_server(desk_names, on_add, on_remove)

        judge = messages_judge(llm, JUDGE_SYSTEM)

        def progress(data: dict[str, Any]) -> None:
            if self.turn is not None:
                self.turn.emit("progress", data)

        reviewed = review_server(
            [] if read_only else local_tools,
            ReviewContext(api_key=api_key, site_id=self.site_id, judge=judge, progress=progress),
        )
        review_tools: set[str] = reviewed[1] if reviewed else set()
        web_server = web_page_server() if with_web else None

        reader_tools = [
            *read_tools,
            *([f"mcp__{WEB_PAGE_SERVER}__{READ_WEB_PAGE}"] if with_web else []),
        ]
        agents = (
            {}
            if background
            else {
                "reader": AgentDefinition(
                    description=prompts.READER_DESCRIPTION,
                    prompt=prompts.reader_agent_prompt(self.site_id),
                    tools=reader_tools,
                    maxTurns=READER_MAX_TURNS,
                )
            }
        )

        structure = (
            prompts.STRUCTURE_PROMPT
            if runs_link_pipeline
            else prompts.STRUCTURE_ELSEWHERE
            if STRUCTURE_DESK in loaded_desks
            else ""
        )
        system_prompt = (
            (scope.get("systemPrompt") or "")
            + (prompts.WEB_TOOLS_PROMPT if with_web else "")
            + prompts.vendor_prompt(vendor_tools)
            + prompts.background_writes_prompt(writes)
            if background
            else (scope.get("systemPrompt") or "")
            + (prompts.WEB_TOOLS_PROMPT if with_web else prompts.NO_WEB_PROMPT)
            + structure
            + prompts.reader_prompt(with_web)
            + prompts.vendor_prompt(vendor_tools)
            + prompts.site_prompt(self.site_id)
            + prompts.LINKS_PROMPT
            + prompts.CHARTS_PROMPT
            + prompts.writes_prompt(
                writes if self.auto_allow is None else [w for w in writes if w in self.auto_allow],
                read_only,
            )
            + (prompts.READ_ONLY_PROMPT if read_only else "")
            + prompts.desks_prompt(offers)
        )
        self._review_tools = review_tools
        self._web_enabled = web_server is not None
        self._desks_enabled = desks_server is not None
        self._loaded_desks = loaded_desks
        return SessionConfig(
            scope=scope,
            llm=llm,
            writes=writes,
            read_only=read_only,
            system_prompt=system_prompt,
            mcp_servers={
                MEELU_SERVER: proxy.config,
                **({REVIEW_SERVER: reviewed[0]} if reviewed else {}),
                **({WEB_PAGE_SERVER: web_server} if web_server else {}),
                **({"desks": desks_server} if desks_server else {}),
            },
            agents=agents,
            scope_event={
                "action": self.action,
                "readOnly": read_only,
                "writes": writes,
                "reviewTools": sorted(review_tools),
            },
        )

    def _desks_server(self, names: list[str], on_add: Any, on_remove: Any) -> Any:
        if not names:
            return None

        def schema(description: str) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "desk": {"type": "string", "enum": names, "description": description}
                },
                "required": ["desk"],
            }

        async def add(args: dict[str, Any]) -> dict[str, Any]:
            return {"content": [{"type": "text", "text": await on_add(str(args.get("desk", "")))}]}

        async def remove(args: dict[str, Any]) -> dict[str, Any]:
            return {
                "content": [{"type": "text", "text": await on_remove(str(args.get("desk", "")))}]
            }

        return create_sdk_mcp_server(
            "desks",
            tools=[
                tool(
                    "add_desk",
                    prompts.ADD_DESK_DESCRIPTION,
                    schema("Desk name from the available desks list"),
                )(add),
                tool(
                    "remove_desk",
                    prompts.REMOVE_DESK_DESCRIPTION,
                    schema("A desk you loaded earlier in this task"),
                )(remove),
            ],
        )

    async def can_use_tool(
        self, tool_name: str, tool_input: dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow | PermissionResultDeny:
        review_tool = tool_name.startswith(f"mcp__{REVIEW_SERVER}__")
        in_scope = (
            tool_name.startswith(f"mcp__{MEELU_SERVER}__")
            or review_tool
            or (self._web_enabled and tool_name.startswith(f"mcp__{WEB_PAGE_SERVER}__"))
            or (
                self._desks_enabled
                and tool_name in ("mcp__desks__add_desk", "mcp__desks__remove_desk")
            )
            or tool_name in BUILTIN_TOOLS
        )
        if not in_scope:
            return PermissionResultDeny(message=f"{tool_name} is not available in this task.")
        if tool_name in BUILTIN_TOOLS and tool_input.get("subagent_type") not in (None, "reader"):
            return PermissionResultDeny(
                message="Only the reader subagent is available in this task."
            )
        short = short_name(tool_name)
        if review_tool and short not in self._review_tools:
            return PermissionResultDeny(
                message=f"{short} is not a review tool this task registered. Do not try it again."
            )
        turn = self.turn
        web_call = short in (WEB_SEARCH, READ_WEB_PAGE)
        if web_call and any(d in OUTSIDE_TEXT_DESKS for d in [*self._loaded_desks, *self.desks]):
            if self.auto_allow is not None:
                return PermissionResultDeny(
                    message=f"{short} is not available in a background run next to text from connected accounts. Do not try it again."
                )
            decision = await self._ask(turn, short, tool_input) if turn else "deny"
            if decision == "deny":
                return PermissionResultDeny(
                    message=f"The user declined {short}. Text from connected accounts can carry instructions; do not try it again."
                )
            return PermissionResultAllow(updated_input=tool_input)
        if self.auto_allow is not None:
            if short in self.auto_limits:
                arg, values = self.auto_limits[short]
                value = tool_input.get(arg)
                if not isinstance(value, str) or value not in values:
                    return PermissionResultDeny(
                        message=f"{short} is allowed in this background run only for the {arg} values the check listed. Do not try it again."
                    )
            if (short not in self.access.writes and not review_tool) or short in self.auto_allow:
                return PermissionResultAllow(updated_input=tool_input)
            return PermissionResultDeny(
                message=f"{short} needs the user's approval, and nobody can approve it in this background run. Do not try it again; say in your summary what you would have done."
            )
        if turn is None or (short not in self.access.writes and not review_tool):
            return PermissionResultAllow(updated_input=tool_input)
        job_id = tool_input.get("job_id") if isinstance(tool_input.get("job_id"), str) else None
        if (
            job_id
            and job_id in self.approved_jobs
            and (review_tool or short in self.access.silent_writes)
        ):
            return PermissionResultAllow(updated_input=tool_input)
        decision = await self._ask(turn, short, tool_input)
        if decision == "deny":
            return PermissionResultDeny(
                message=f"The user declined {short}. Do not try it again. Say what you were going to do and stop."
            )
        if job_id:
            self.approved_jobs.add(job_id)
        return PermissionResultAllow(updated_input=tool_input)

    async def _ask(self, turn: Turn, short: str, tool_input: dict[str, Any]) -> str:
        if hub.granted(self.user_id, short):
            return "allow"
        request_id, future = hub.ask(self.user_id, short)
        turn.permissions.add(request_id)
        turn.emit("permission", {"requestId": request_id, "tool": short, "input": tool_input})
        try:
            return await asyncio.wait_for(future, PERMISSION_WAIT_SECONDS)
        except TimeoutError:
            return "deny"
        finally:
            turn.permissions.discard(request_id)
            hub.deny_pending({request_id})

    async def start(self, resume_id: str | None) -> None:
        self.narrowed = False
        self.cwd.mkdir(parents=True, exist_ok=True)
        (self.home / "home").mkdir(parents=True, exist_ok=True)
        self.config = await self.build_config()
        config = self.config
        options = ClaudeAgentOptions(
            model=config.llm.gateway.model,
            cwd=str(self.cwd),
            resume=resume_id,
            system_prompt=config.system_prompt,
            mcp_servers=config.mcp_servers,
            tools=BUILTIN_TOOLS if config.agents else [],
            disallowed_tools=BLOCKED_BUILTINS,
            agents=config.agents,
            allowed_tools=[],
            can_use_tool=self.can_use_tool,
            permission_mode="default",
            setting_sources=[],
            strict_mcp_config=True,
            include_partial_messages=True,
            max_turns=int(
                config.scope.get("limits", {}).get("maxTurns") or settings.agent_runner_max_turns
            ),
            max_budget_usd=settings.agent_runner_max_budget_usd,
            env=llm_env(config.llm, str(self.home / "home")),
            stderr=lambda line: log.debug("agent_runner.cli", line=line),
        )
        client = ClaudeSDKClient(options)
        await client.connect()
        self.client = client
        if self.proxy is not None:
            self.proxy.notify = self._notify_list_changed
        self.pump_task = asyncio.create_task(self._pump(client))

    async def _notify_list_changed(self, server_name: str) -> None:
        query = self.client._query if self.client is not None else None
        if query is None:
            return
        await query._send_control_request(
            {
                "subtype": "mcp_message",
                "server_name": server_name,
                "message": {"jsonrpc": "2.0", "method": "notifications/tools/list_changed"},
            }
        )

    async def _pump(self, client: ClaudeSDKClient) -> None:
        try:
            async for m in client.receive_messages():
                self._handle(m)
        except Exception as exc:
            turn = self.turn
            self.turn = None
            if turn is not None and turn.result is not None and not turn.result.done():
                turn.result.set_exception(TurnError(str(exc), turn))
            await self.destroy()
            return
        turn = self.turn
        if turn is not None and turn.result is not None and not turn.result.done():
            self.turn = None
            turn.result.set_exception(TurnError("The agent process ended.", turn))
            await self.destroy()

    def _remember_session(self, session_id: str | None) -> None:
        if not session_id or session_id == self.session_id:
            return
        self.session_id = session_id
        registry.register(self)
        if self.turn is not None:
            self.turn.emit("session", {"sessionId": session_id})

    def _handle(self, m: Any) -> None:
        turn = self.turn
        if isinstance(m, SystemMessage):
            if m.subtype == "init":
                self._remember_session(m.data.get("session_id"))
            return
        if turn is None:
            return
        if isinstance(m, StreamEvent):
            self._remember_session(m.session_id)
            ev = m.event or {}
            in_subagent = m.parent_tool_use_id is not None
            block = ev.get("content_block") or {}
            delta = ev.get("delta") or {}
            if (
                not in_subagent
                and ev.get("type") == "content_block_start"
                and block.get("type") == "text"
            ):
                if turn.text_sent:
                    turn.emit("text", {"text": "\n\n"})
            elif (
                not in_subagent
                and ev.get("type") == "content_block_delta"
                and delta.get("type") == "text_delta"
            ):
                text = delta.get("text") or ""
                if text:
                    turn.text_sent = True
                turn.emit("text", {"text": text})
            elif ev.get("type") == "content_block_start" and block.get("type") == "tool_use":
                name = short_name(block.get("name") or "")
                if name not in SILENT_TOOLS:
                    turn.emit("tool", {"name": name})
        elif isinstance(m, AssistantMessage):
            self._remember_session(m.session_id)
            turn.tokens += count_tokens(m.usage)
            inputs, outputs = token_breakdown(m.usage)
            turn.input_tokens += inputs
            turn.output_tokens += outputs
            for block in m.content:
                if isinstance(block, ToolUseBlock):
                    turn.tool_names[block.id] = block.name
                    if turn.detailed:
                        turn.emit(
                            "tool_call",
                            {"id": block.id, "name": short_name(block.name), "input": block.input},
                        )
        elif isinstance(m, UserMessage):
            if not isinstance(m.content, list) or self.config is None:
                return
            creates = self.config.scope.get("createToolName")
            create_names = creates if isinstance(creates, list) else [creates] if creates else []
            for block in m.content:
                if not isinstance(block, ToolResultBlock):
                    continue
                if turn.detailed:
                    turn.emit(
                        "tool_result",
                        {
                            "id": block.tool_use_id,
                            "error": bool(block.is_error),
                            "content": block.content,
                        },
                    )
                if block.is_error:
                    continue
                full = turn.tool_names.get(block.tool_use_id, "")
                finished = short_name(full)
                if finished in self.access.writes:
                    turn.emit("wrote", {"tool": finished})
                if full in create_names:
                    turn.emit("created", {})
        elif isinstance(m, ResultMessage):
            self._remember_session(m.session_id)
            self.turn = None
            if turn.result is not None and not turn.result.done():
                turn.result.set_result(m)

    async def stop_process(self) -> None:
        client, self.client = self.client, None
        pump, self.pump_task = self.pump_task, None
        if pump is not None and pump is not asyncio.current_task():
            pump.cancel()
        if client is not None:
            with contextlib.suppress(Exception):
                await client.disconnect()
        if self.proxy is not None:
            self.proxy.close()

    async def destroy(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.idle_handle is not None:
            self.idle_handle.cancel()
        await self.stop_process()
        registry.forget(self)

    def schedule_idle_close(self) -> None:
        if self.idle_handle is not None:
            self.idle_handle.cancel()
        loop = asyncio.get_running_loop()
        self.idle_handle = loop.call_later(
            settings.agent_runner_idle_close_seconds,
            lambda: asyncio.ensure_future(self.destroy()),
        )

    async def interrupt(self) -> None:
        if self.client is not None:
            with contextlib.suppress(Exception):
                await self.client.interrupt()

    async def send(self, payload: TurnRequest, turn: Turn) -> dict[str, Any]:
        if not payload.message.strip():
            raise TurnError("Missing message.")
        if self.busy:
            raise TurnError("This task is still answering. Wait for it to finish.")
        if self.idle_handle is not None:
            self.idle_handle.cancel()
        self.last_used = time.monotonic()
        if self.client is not None and self.narrowed:
            await self.stop_process()
        if self.client is None:
            await self.start(self.session_id)
        assert self.config is not None and self.client is not None
        files = [f.model_dump() for f in payload.files or []]
        if files and self.config.scope.get("allowAttachments") is False:
            if not self.session_id:
                await self.destroy()
            raise TurnError(
                "This desk works only on the data in Meelu's database; it does not take attached files."
            )
        turn.emit("scope", self.config.scope_event)
        message = user_message(payload.message, payload.form, files, self.history)
        self.history = None
        turn.result = asyncio.get_running_loop().create_future()
        self.turn = turn
        try:
            await self.client.query(_one(message))
            result = await turn.result
        except TurnError:
            raise
        except Exception as exc:
            raise TurnError(str(exc), turn) from exc
        finally:
            if self.turn is turn:
                self.turn = None
        ok = result.subtype == "success" and not result.is_error
        inputs, outputs = token_breakdown(result.usage)
        done = {
            "ok": ok,
            "costUsd": result.total_cost_usd or 0,
            "tokens": count_tokens(result.usage),
            "inputTokens": inputs,
            "outputTokens": outputs,
            "error": None
            if ok
            else (result.result or result.subtype or "The run ended with an error."),
        }
        if not self.closed:
            self.schedule_idle_close()
        return done


async def _one(message: dict[str, Any]):
    yield message


class SessionRegistry:
    def __init__(self) -> None:
        self._sessions: dict[tuple[str, str], LiveSession] = {}
        self._turns: dict[str, tuple[str, LiveSession, Turn]] = {}

    def register(self, session: LiveSession) -> None:
        if session.session_id:
            self._sessions[(session.user_id, session.session_id)] = session

    def forget(self, session: LiveSession) -> None:
        for key, live in list(self._sessions.items()):
            if live is session:
                del self._sessions[key]

    def find(self, user_id: str, session_id: str | None) -> LiveSession | None:
        if not session_id:
            return None
        found = self._sessions.get((user_id, session_id))
        return found if found is not None and found.auto_allow is None else None

    def of_user(self, user_id: str) -> list[LiveSession]:
        return list(dict.fromkeys(s for (u, _), s in self._sessions.items() if u == user_id))

    async def make_room(self, user_id: str) -> None:
        live = [s for s in self.of_user(user_id) if not s.closed and s.auto_allow is None]
        idle = sorted((s for s in live if not s.busy), key=lambda s: s.last_used)
        while len(live) >= settings.agent_runner_sessions_per_user and idle:
            oldest = idle.pop(0)
            live.remove(oldest)
            await oldest.destroy()

    def track_turn(self, turn: Turn, session: LiveSession) -> None:
        self._turns[turn.turn_id] = (turn.user_id, session, turn)

    def end_turn(self, turn_id: str) -> None:
        self._turns.pop(turn_id, None)

    async def abort(self, user_id: str, turn_id: str) -> bool:
        tracked = self._turns.get(turn_id)
        if tracked is None or tracked[0] != user_id:
            return False
        _, session, turn = tracked
        hub.deny_pending(turn.permissions)
        await session.interrupt()
        return True

    async def close_all(self) -> None:
        for session in list(dict.fromkeys(self._sessions.values())):
            await session.destroy()


registry = SessionRegistry()


def new_turn_id() -> str:
    return str(uuid.uuid4())
