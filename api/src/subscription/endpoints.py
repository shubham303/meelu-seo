from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import current_user_id
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.subscription.schemas import (
    ChangePreview,
    CheckoutResponse,
    CreditGrantRecord,
    CreditPackChoice,
    PlanChoice,
    PlanResponse,
    PortalResponse,
    WebhookResponse,
)
from src.subscription.service import subscription_service

router = APIRouter()


@router.get("/plan")
async def get_plan(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> PlanResponse:
    return await subscription_service.plan(db, user_id)


@router.post("/plan/checkout", status_code=201)
async def start_checkout(
    body: PlanChoice,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> CheckoutResponse:
    return await subscription_service.checkout(db, user_id, body)


@router.post("/plan/credits/checkout", status_code=201)
async def start_credit_checkout(
    body: CreditPackChoice,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> CheckoutResponse:
    return await subscription_service.checkout_credits(db, user_id, body)


@router.get("/plan/credits/grants")
async def list_credit_grants(
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[CreditGrantRecord]:
    return await subscription_service.credit_grants(db, user_id, paging)


@router.post("/plan/change/preview")
async def preview_change(
    body: PlanChoice,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> ChangePreview:
    return await subscription_service.preview_change(db, user_id, body)


@router.post("/plan/change")
async def change_plan(
    body: PlanChoice,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> PlanResponse:
    return await subscription_service.change(db, user_id, body)


@router.post("/plan/change/cancel")
async def cancel_change(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> PlanResponse:
    return await subscription_service.cancel_change(db, user_id)


@router.post("/plan/cancel")
async def cancel_plan(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> PlanResponse:
    return await subscription_service.set_cancel(db, user_id, True)


@router.post("/plan/resume")
async def resume_plan(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> PlanResponse:
    return await subscription_service.set_cancel(db, user_id, False)


@router.post("/plan/portal")
async def open_portal(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> PortalResponse:
    return await subscription_service.portal(db, user_id)


@router.post("/payments/webhooks/dodo")
async def dodo_webhook(request: Request, db: AsyncSession = Depends(get_db)) -> WebhookResponse:
    await subscription_service.handle_webhook(
        db, await request.body(), {k.lower(): v for k, v in request.headers.items()}
    )
    return WebhookResponse()
