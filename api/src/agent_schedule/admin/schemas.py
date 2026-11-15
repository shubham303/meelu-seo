from pydantic import Field

from src.agent_schedule.constants import RUN_LIMIT_MAX, RunStatus
from src.agent_schedule.schemas import DefinitionRecord, OffsetPagination, RunRecord
from src.core.schemas import EntityModel, JsDateTime, RequestModel
from src.subscription.schemas import AccountPlan, CreditsView


class AdminMe(EntityModel):
    admin: bool


class AgentStats(DefinitionRecord):
    keep_null = frozenset({"approvalRate", "model"})

    runs: int
    model_runs: int
    skipped: int
    failed: int
    approval_rate: float | None
    sites_on: int


class AgentPatchRequest(RequestModel):
    enabled: bool | None = None
    every_days: int | None = Field(default=None, ge=1, le=365)
    prompt: str | None = Field(default=None, max_length=20000)
    check: str | None = Field(default=None, min_length=1, max_length=100)


class AdminRunFilters(RequestModel):
    status: RunStatus | None = None
    limit: int = Field(default=50, ge=1, le=RUN_LIMIT_MAX)
    offset: int = Field(default=0, ge=0)


class AdminRun(RunRecord):
    domain: str
    agent_name: str | None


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
