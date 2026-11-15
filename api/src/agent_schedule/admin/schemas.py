from datetime import datetime

from pydantic import Field

from src.agent_schedule.constants import RUN_LIMIT_MAX, DeskName, RunStatus
from src.agent_schedule.schemas import DefinitionRecord, OffsetPagination, RunEvent, RunRecord
from src.core.schemas import EntityModel, JsDateTime, RequestModel
from src.subscription.schemas import AccountPlan, CreditsView


class AdminMe(EntityModel):
    admin: bool


class AgentStats(DefinitionRecord):
    keep_null = frozenset({"approvalRate", "model"})

    runs: int
    model_runs: int
    waiting: int
    skipped: int
    failed: int
    approval_rate: float | None
    sites_on: int


class AgentPatchRequest(RequestModel):
    enabled: bool | None = None
    every_days: int | None = Field(default=None, ge=1, le=365)
    prompt: str | None = Field(default=None, max_length=20000)
    check: str | None = Field(default=None, min_length=1, max_length=100)


class AdminRunScope(RequestModel):
    q: str | None = Field(default=None, max_length=200)
    user_id: str | None = None
    site_id: str | None = None
    desk: list[DeskName] | None = None
    agent: list[str] | None = None
    created_after: datetime | None = None
    created_before: datetime | None = None


class AdminRunFilters(AdminRunScope):
    status: list[RunStatus] | None = None
    limit: int = Field(default=50, ge=1, le=RUN_LIMIT_MAX)
    offset: int = Field(default=0, ge=0)


class AdminRun(RunRecord):
    user_id: str
    email: str
    domain: str
    agent_name: str | None
    desk: str | None


class AdminRunEventsPage(EntityModel):
    run: AdminRun
    events: list[RunEvent]
    has_more: bool


class AdminRunPage(EntityModel):
    data: list[AdminRun]
    pagination: OffsetPagination


class AdminUser(EntityModel):
    keep_null = frozenset({"name"})

    id: str
    email: str
    name: str | None
    is_active: bool
    created_at: JsDateTime
    sites: int
    recent_runs: int
    plan: AccountPlan
    credits: CreditsView


class AddCreditsRequest(RequestModel):
    credits: int = Field(ge=1, le=1_000_000)
    note: str | None = Field(default=None, max_length=300)


class AdminUserPage(EntityModel):
    data: list[AdminUser]
    pagination: OffsetPagination


class AdminSite(EntityModel):
    keep_null = frozenset({"lastCrawledAt", "lastRunAt"})

    id: str
    domain: str
    name: str
    owner_email: str
    created_at: JsDateTime
    last_crawled_at: JsDateTime | None
    desks: list[str]
    recent_runs: int
    last_run_at: JsDateTime | None


class AdminSitePage(EntityModel):
    data: list[AdminSite]
    pagination: OffsetPagination


class VendorSpend(EntityModel):
    domain: str
    capability: str
    provider: str
    calls: int
    cache_hits: int
    vendor_cost_micros: int


class ModelSpend(EntityModel):
    model: str
    calls: int
    cost_micros: int


class SiteSpend(EntityModel):
    site_id: str
    domain: str
    vendor_micros: int
    model_micros: int


class SpendResponse(EntityModel):
    days: int
    vendor_micros: int
    model_micros: int
    vendors: list[VendorSpend]
    models: list[ModelSpend]
    sites: list[SiteSpend]
