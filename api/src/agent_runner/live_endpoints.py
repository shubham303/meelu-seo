import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_runner.hub import hub
from src.agent_runner.runner import KEEPALIVE_SECONDS, stream_turn
from src.agent_runner.schemas import (
    OkResponse,
    PermissionDecisionRequest,
    StartedResponse,
    TurnRequest,
)
from src.agent_runner.session import registry
from src.agent_runner.site_summary import start_describe
from src.auth import current_user_id
from src.core.database import get_db
from src.providers.errors import NoCreditsError
from src.sites.repository import sites
from src.subscription import credits
from src.subscription.access import account_plan, ai_refusal

router = APIRouter(prefix="/agent/runner")

STREAM_HEADERS = {"cache-control": "no-cache, no-transform", "x-accel-buffering": "no"}


async def _own_site(db: AsyncSession, user_id: str, site_id: str) -> None:
    if await sites.get(db, user_id, site_id) is None:
        raise HTTPException(404, f"No website {site_id} in this workspace.")


@router.post("/turns")
async def start_turn(
    body: TurnRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> StreamingResponse:
    not_in_plan = ai_refusal(await account_plan(db, user_id))
    if not_in_plan:
        raise HTTPException(402, not_in_plan)
    refused = await credits.refusal(db, user_id)
    if refused:
        raise NoCreditsError(refused)
    if body.site_id:
        await _own_site(db, user_id, body.site_id)
    await db.commit()
    return StreamingResponse(
        stream_turn(user_id, body), media_type="text/event-stream", headers=STREAM_HEADERS
    )


@router.post("/turns/{turn_id}/abort")
async def abort_turn(turn_id: str, user_id: str = Depends(current_user_id)) -> OkResponse:
    return OkResponse(ok=await registry.abort(user_id, turn_id))


@router.post("/permissions/{request_id}")
async def answer_permission(
    request_id: str,
    body: PermissionDecisionRequest,
    user_id: str = Depends(current_user_id),
) -> OkResponse:
    return OkResponse(ok=hub.answer(user_id, request_id, body.decision))


@router.post("/sites/{site_id}/describe")
async def describe(
    site_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> StartedResponse:
    await _own_site(db, user_id, site_id)
    if not (await account_plan(db, user_id)).background_ai:
        return StartedResponse(started=False)
    return StartedResponse(started=start_describe(user_id, site_id))


async def _user_events(request: Request, user_id: str) -> AsyncIterator[bytes]:
    queue = hub.subscribe(user_id)
    try:
        yield b": connected\n\n"
        while not await request.is_disconnected():
            try:
                item = await asyncio.wait_for(queue.get(), KEEPALIVE_SECONDS)
            except TimeoutError:
                yield b": keepalive\n\n"
                continue
            yield f"data: {json.dumps(item, default=str)}\n\n".encode()
    finally:
        hub.unsubscribe(user_id, queue)


@router.get("/events")
async def user_events(
    request: Request, user_id: str = Depends(current_user_id)
) -> StreamingResponse:
    return StreamingResponse(
        _user_events(request, user_id), media_type="text/event-stream", headers=STREAM_HEADERS
    )
