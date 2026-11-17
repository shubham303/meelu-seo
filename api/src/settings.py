from pathlib import Path

from pydantic import field_validator
from pydantic_settings import SettingsConfigDict

from src.core.env import EnvSettings


class Settings(EnvSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://craftmate:craftmate@localhost:5434/craftmate"
    database_pool_max: int = 20
    migrate_database_url: str | None = None

    session_cookie_name: str = "meelu_session"
    session_lifetime_seconds: int = 60 * 60 * 24 * 30
    session_cookie_secure: bool = True
    session_purge_minutes: int = 60

    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
    ]
    app_origins: list[str] = []
    api_docs_enabled: bool = False

    auth_jwks_url: str = ""
    auth_issuer: str = ""
    auth_audience: str = ""

    dodo_payments_api_key: str = ""
    dodo_payments_webhook_secret: str = ""
    dodo_payments_base_url: str = "https://test.dodopayments.com"
    dodo_payments_return_url: str = "http://localhost:3000/dashboard/settings?tab=plan"
    dodo_payments_starter_monthly_product_id: str = ""
    dodo_payments_starter_yearly_product_id: str = ""
    dodo_payments_growth_monthly_product_id: str = ""
    dodo_payments_growth_yearly_product_id: str = ""
    dodo_payments_pro_monthly_product_id: str = ""
    dodo_payments_pro_yearly_product_id: str = ""
    dodo_payments_credit_pack_product_id: str = ""

    plan_rollover_months: int = 3
    plan_credit_pack_credits: int = 500
    plan_free_trial_credits: int = 100
    plan_credit_pack_cents: int = 500
    plan_contact_email: str = "hello@meelu.tech"

    dataforseo_auth: str = ""
    dataforseo_base_url: str = "https://api.dataforseo.com"
    dataforseo_chatgpt_model: str = "gpt-6-luna"
    dataforseo_claude_model: str = "claude-haiku-5-5"
    composio_api_key: str = ""
    composio_base_url: str = "https://backend.composio.dev/api/v3.1"
    wordpress_com_client_id: str = ""
    wordpress_com_client_secret: str = ""
    google_business_profile_client_id: str = ""
    google_business_profile_client_secret: str = ""
    parallel_api_key: str = ""
    parallel_base_url: str = "https://api.parallel.ai"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api"
    openrouter_model: str = "deepseek/deepseek-v4.1-flash"

    llm_default_model: str = "anthropic/claude-haiku-5.5"
    llm_catalog_ttl_seconds: int = 6 * 60 * 60
    llm_stream_timeout_seconds: float = 600.0
    llm_stream_max_seconds: float = 1200.0
    paid_calls_per_user: int = 10
    paid_call_wait_seconds: float = 60.0
    llm_max_output_tokens: int = 32_000
    llm_max_request_mb: float = 20.0
    connected_apps_sweep_minutes: int = 60

    log_level: str = "INFO"
    log_slow_request_ms: int = 1000
    sentry_dsn: str = ""
    sentry_environment: str = "local"

    agent_data_dir: Path = Path.home() / ".meelu" / "agent-data"
    agent_statement_timeout_ms: int = 30000
    agent_work_mem: str = "64MB"
    agent_max_frame_rows: int = 200000
    agent_max_sql_rows: int = 500
    agent_max_workspace_rows: int = 50000
    agent_tenant_connections: int = 3
    agent_allowed_hosts: list[str] = ["127.0.0.1:*", "localhost:*", "agent:8484"]
    agent_max_workspace_bytes: int = 2 * 1024**3
    agent_max_result_bytes: int = 5 * 1024**2
    agent_max_frame_bytes: int = 256 * 1024**2
    agent_tool_concurrency: int = 4
    agent_temp_file_limit: str = "1GB"
    agent_max_models: int = 50
    agent_workspace_ttl_hours: int = 12
    agent_workspace_sweep_minutes: int = 60

    encryption_key: str = ""

    agent_runner_api_url: str = "http://localhost:8100"
    agent_runner_mcp_url: str = "http://127.0.0.1:8484/mcp/"
    agent_runner_data_dir: Path = Path.home() / ".meelu" / "agent-runner"
    agent_runner_idle_close_seconds: int = 5 * 60
    agent_runner_sessions_per_user: int = 6
    agent_runner_max_turns: int = 24
    agent_runner_max_budget_usd: float = 50.0
    agent_runner_summary_sweep_minutes: int = 30
    agent_runner_summary_first_sweep_seconds: int = 60
    agent_runner_tasks_kept: int = 30
    agent_runner_tasks_max_age_days: int = 7

    meelu_admin_emails: str = ""
    meelu_agent_schedule_enabled: bool = True
    meelu_agent_schedule_minutes: int = 5
    meelu_agent_schedule_concurrency: int = 6
    meelu_agent_schedule_per_site: int = 2
    meelu_agent_schedule_first_seconds: int = 90
    meelu_agent_queue_poll_seconds: int = 5
    meelu_agent_run_events_keep_days: int = 30

    @field_validator("cors_origins")
    @classmethod
    def _no_wildcard_origin(cls, origins: list[str]) -> list[str]:
        if "*" in origins:
            raise ValueError("CORS_ORIGINS cannot contain '*': the api sends credentialed cookies.")
        return origins


settings = Settings()
