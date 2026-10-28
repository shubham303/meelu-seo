from fastapi import APIRouter

from src.server_info.schemas import ServerInfoResponse
from src.settings import settings

router = APIRouter()


@router.get("/server")
async def get_server_info() -> ServerInfoResponse:
    return ServerInfoResponse(
        agent_mcp_url=settings.agent_public_url or None,
        billing_enabled=settings.billing_enabled,
        local_seo_enabled=settings.local_seo_enabled,
    )
