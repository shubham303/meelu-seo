from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.site_pages.repositories.pages import site_pages
from src.technical_seo.tickets.repository import site_issue_tickets
from src.technical_seo.tickets.schemas import TicketDeleted, TicketRecord, TicketSaveRequest

TICKET_NOT_FOUND = "Ticket not found."
PAGE_NOT_FOUND = "No crawled page has the url {url!r}. Pass a url from site_pages, or no page_url for the whole problem."


class SiteIssueTicketService:
    async def list(self, db: AsyncSession, site_id: str) -> list[TicketRecord]:
        return await site_issue_tickets.list(db, site_id)

    async def by_kind(self, db: AsyncSession, site_id: str) -> dict[str, str]:
        return {
            t.kind: t.url for t in await site_issue_tickets.list(db, site_id) if t.page_id is None
        }

    async def save(
        self, db: AsyncSession, user_id: str, site_id: str, body: TicketSaveRequest
    ) -> TicketRecord:
        page_id = None
        if body.page_url:
            page_id = await site_pages.id_by_url(db, site_id, body.page_url)
            if page_id is None:
                raise HTTPException(404, PAGE_NOT_FOUND.format(url=body.page_url))
        ticket_id = await site_issue_tickets.upsert(
            db, user_id, site_id, body.kind, page_id, body.url, body.app
        )
        record = await site_issue_tickets.get(db, site_id, ticket_id)
        if record is None:
            raise HTTPException(404, TICKET_NOT_FOUND)
        return record

    async def delete(self, db: AsyncSession, site_id: str, ticket_id: str) -> TicketDeleted:
        if not await site_issue_tickets.delete(db, site_id, ticket_id):
            raise HTTPException(404, TICKET_NOT_FOUND)
        return TicketDeleted(id=ticket_id)


site_issue_ticket_service = SiteIssueTicketService()
