from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.technical_seo.tickets.schemas import TicketDeleted, TicketRecord, TicketSaveRequest
from src.technical_seo.tickets.service import site_issue_ticket_service

router = APIRouter(prefix="/site/technical-seo/tickets")


@router.get("")
async def list_tickets(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> list[TicketRecord]:
    return await site_issue_ticket_service.list(db, ctx.site_id)


@router.put("")
async def save_ticket(
    body: TicketSaveRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TicketRecord:
    return await site_issue_ticket_service.save(db, ctx.user_id, ctx.site_id, body)


@router.delete("/{ticket_id}")
async def delete_ticket(
    ticket_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> TicketDeleted:
    return await site_issue_ticket_service.delete(db, ctx.site_id, ticket_id)
