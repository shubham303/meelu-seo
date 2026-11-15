import json
from typing import get_args

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import current_user_id
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.llm import request as llm_request
from src.llm.schemas import LlmCallResponse, Purpose
from src.llm.service import anthropic_error, llm_service
from src.settings import settings
from src.sites.repository import sites

router = APIRouter()

MESSAGES_PATH = "/llm/v1/messages"
PURPOSES = frozenset(get_args(Purpose))


@router.get("/llm/calls")
async def list_calls(
    model: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[LlmCallResponse]:
    return await llm_service.list_calls(db, user_id, model, paging)


@router.post(MESSAGES_PATH)
async def create_message(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> Response:
    site_id = request.headers.get("x-meelu-site") or None
    if site_id and await sites.get(db, user_id, site_id) is None:
        return anthropic_error(404, "not_found_error", f"No website {site_id} in this workspace.")
    purpose = request.headers.get("x-meelu-purpose") or "agent"
    if purpose not in PURPOSES:
        return anthropic_error(400, "invalid_request_error", f"Unknown purpose {purpose}.")
    limit = round(settings.llm_max_request_mb * 1024 * 1024)
    raw = await llm_request.read_limited(request, limit)
    if raw is None:
        return anthropic_error(
            413,
            "request_too_large",
            f"The request is larger than {settings.llm_max_request_mb:g} MB.",
        )
    try:
        body = json.loads(raw)
    except ValueError:
        return anthropic_error(400, "invalid_request_error", "The body must be JSON.")
    if not isinstance(body, dict):
        return anthropic_error(400, "invalid_request_error", "The body must be a JSON object.")
    return await llm_service.messages(db, user_id, site_id, purpose, dict(request.headers), body)
