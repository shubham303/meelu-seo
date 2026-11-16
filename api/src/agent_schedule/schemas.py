from datetime import datetime
from typing import Any

from pydantic import Field

from src.agent_schedule.constants import RUN_LIMIT_MAX, DeskName, RunEventKind, RunStatus
from src.core.schemas import EntityModel, JsDateTime, RequestModel


class DefinitionRecord(EntityModel):
    id: str
    key: str
    desk: str
    name: str
    job: str
    action: str
    check: str
    prompt: str
    every_days: int
    enabled: bool
    version: int
    model: str | None
    writes: list[str]
    needs: list[str]
    desks: list[str]
    providers: list[str]
    web: bool
    created_at: JsDateTime
    updated_at: JsDateTime


class SiteDeskRecord(EntityModel):
    id: str
    site_id: str
    desk: str
    enabled: bool


class RunRecord(EntityModel):
    keep_null = frozenset(
        {"skipReason", "summary", "step", "startedAt", "finishedAt", "heartbeatAt", "error"}
    )

    id: str
    site_id: str
    agent_key: str
    definition_version: int
    status: str
    skip_reason: str | None
    summary: str | None
    step: str | None
    started_at: JsDateTime | None
    finished_at: JsDateTime | None
    heartbeat_at: JsDateTime | None
    tokens_in: int
    tokens_out: int
    error: str | None
    created_at: JsDateTime
    updated_at: JsDateTime


class RunOwned(RunRecord):
    user_id: str


class LastRun(EntityModel):
    keep_null = frozenset({"skipReason", "summary", "finishedAt"})

    status: str
    skip_reason: str | None
    summary: str | None
    finished_at: JsDateTime | None


class DeskAgent(EntityModel):
    keep_null = frozenset({"lastRun"})

    key: str
    name: str
    job: str
    every_days: int
    needs: list[str]
    last_run: LastRun | None
    missing: list[str]


class DeskResponse(EntityModel):
    desk: str
    enabled: bool
    agents: list[DeskAgent]


class DeskUpdateRequest(RequestModel):
    enabled: bool


class DesksUpdateRequest(RequestModel):
    desks: list[DeskName] = Field(max_length=20)


class RunCreateRequest(RequestModel):
    agent_key: str = Field(min_length=1, max_length=100)


class RunScope(RequestModel):
    desk: list[DeskName] | None = None
    agent: list[str] | None = None
    created_after: datetime | None = None
    created_before: datetime | None = None


class RunFilters(RunScope):
    status: list[RunStatus] | None = None
    limit: int = Field(default=20, ge=1, le=RUN_LIMIT_MAX)
    offset: int = Field(default=0, ge=0)


class OffsetPagination(EntityModel):
    total: int
    limit: int
    offset: int
    has_next: bool


class RunSummary(EntityModel):
    total: int
    done: int
    waiting: int
    skipped: int
    failed: int
    stopped: int
    active: int


class RunPage(EntityModel):
    data: list[RunRecord]
    pagination: OffsetPagination


class RunChanges(RequestModel):
    status: RunStatus | None = None
    skip_reason: str | None = None
    summary: str | None = None
    step: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    heartbeat_at: datetime | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    error: str | None = None


class DefinitionChanges(RequestModel):
    enabled: bool | None = None
    every_days: int | None = None
    prompt: str | None = None
    check: str | None = None
    version: int | None = None


class RunEventDraft(RequestModel):
    kind: RunEventKind
    data: dict[str, Any]


class RunEvent(EntityModel):
    seq: int
    kind: str
    data: dict[str, Any]
    created_at: JsDateTime


class RunEventsPage(EntityModel):
    run: RunRecord
    events: list[RunEvent]
    has_more: bool
