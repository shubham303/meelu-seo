from typing import Any, Literal

from pydantic import Field, field_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel

TaskStatus = Literal["idle", "running", "done", "failed"]
MAX_ITEMS = 300


class AgentTaskRecord(EntityModel):
    id: str
    user_id: str
    site_id: str | None
    task_key: str | None
    title: str
    action: str
    empty_hint: str
    draft: dict[str, Any]
    params: dict[str, Any] | None
    suggestions: list[Any]
    is_global: bool
    auto_start: str | None
    prompt_surface: str | None
    status: str
    done: bool
    sdk_session_id: str | None
    items: list[Any]
    created_at: JsDateTime
    updated_at: JsDateTime


class AgentTaskResponse(EntityModel):
    keep_null = frozenset({"siteId", "sessionId", "key"})

    id: str
    key: str | None = Field(validation_alias="task_key")
    title: str
    endpoint: str = Field(validation_alias="action")
    empty_hint: str
    draft: dict[str, Any]
    params: dict[str, Any] | None = None
    suggestions: list[Any]
    global_: bool = Field(validation_alias="is_global", serialization_alias="global")
    auto_start: str | None = None
    prompt_surface: str | None = None
    site_id: str | None
    status: str
    done: bool
    session_id: str | None = Field(validation_alias="sdk_session_id")
    created_at: JsDateTime
    updated_at: JsDateTime


class AgentTaskDetailResponse(AgentTaskResponse):
    items: list[Any]


class AgentTaskCreateRequest(RequestModel):
    id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    key: str | None = Field(default=None, max_length=500)
    title: str = Field(min_length=1, max_length=500)
    endpoint: str = Field(min_length=1, max_length=200)
    empty_hint: str = Field(default="", max_length=2000)
    draft: dict[str, Any] = Field(default_factory=dict)
    params: dict[str, str] | None = None
    suggestions: list[Any] = Field(default_factory=list)
    global_: bool = Field(default=False, alias="global")
    auto_start: str | None = Field(default=None, max_length=20000)
    prompt_surface: str | None = Field(default=None, max_length=100)
    site_id: str | None = None


class AgentTaskUpdateRequest(RequestModel):
    status: TaskStatus | None = None
    done: bool | None = None
    session_id: str | None = Field(default=None, max_length=200)
    items: list[Any] | None = None

    @field_validator("items")
    @classmethod
    def _cap(cls, items: list[Any] | None) -> list[Any] | None:
        return None if items is None else items[-MAX_ITEMS:]


class AgentTaskDeleteResponse(EntityModel):
    id: str


class FileAttachment(RequestModel):
    name: str = Field(max_length=500)
    type: str = Field(max_length=200)
    data: str = Field(max_length=3_000_000)


class HistoryTurn(RequestModel):
    role: Literal["user", "assistant"]
    text: str


class TurnRequest(RequestModel):
    action: str = Field(min_length=1, max_length=200)
    site_id: str | None = None
    message: str = Field(max_length=200_000)
    session_id: str | None = Field(default=None, max_length=200)
    form: dict[str, Any] = Field(default_factory=dict)
    params: dict[str, str] | None = None
    files: list[FileAttachment] | None = Field(default=None, max_length=5)
    history: list[HistoryTurn] | None = None
    model: str | None = Field(default=None, max_length=300)


class PermissionDecisionRequest(RequestModel):
    decision: Literal["allow", "always", "full", "deny"]


class OkResponse(EntityModel):
    ok: bool


class StartedResponse(EntityModel):
    started: bool

