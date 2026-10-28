from typing import ClassVar

from src.core.schemas import EntityModel


class ServerInfoResponse(EntityModel):
    keep_null: ClassVar[frozenset[str]] = frozenset({"agentMcpUrl"})

    agent_mcp_url: str | None
    billing_enabled: bool
    local_seo_enabled: bool
