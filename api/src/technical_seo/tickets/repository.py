from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.site_pages.models.site_page import SitePage
from src.technical_seo.models.site_issue_ticket import SiteIssueTicket
from src.technical_seo.tickets.schemas import TicketRecord

TICKET_ID_PREFIX = "tkt"


def _select():
    return select(SiteIssueTicket, SitePage.url).outerjoin(
        SitePage, SitePage.id == SiteIssueTicket.page_id
    )


def _record(row: SiteIssueTicket, page_url: str | None) -> TicketRecord:
    return TicketRecord.model_validate({**row.__dict__, "page_url": page_url})


class SiteIssueTicketRepository:
    async def list(self, db: AsyncSession, site_id: str) -> list[TicketRecord]:
        rows = await db.execute(
            _select()
            .where(SiteIssueTicket.site_id == site_id)
            .order_by(SiteIssueTicket.created_at.desc())
        )
        return [_record(t, u) for t, u in rows.all()]

    async def get(self, db: AsyncSession, site_id: str, ticket_id: str) -> TicketRecord | None:
        row = (
            await db.execute(
                _select().where(SiteIssueTicket.site_id == site_id, SiteIssueTicket.id == ticket_id)
            )
        ).first()
        return None if row is None else _record(row[0], row[1])

    async def upsert(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        kind: str,
        page_id: str | None,
        url: str,
        app: str | None,
    ) -> str:
        now = datetime.now(UTC)
        stmt = insert(SiteIssueTicket).values(
            id=uid(TICKET_ID_PREFIX),
            user_id=user_id,
            site_id=site_id,
            kind=kind,
            page_id=page_id,
            url=url,
            app=app,
            created_at=now,
            updated_at=now,
        )
        ticket_id = await db.scalar(
            stmt.on_conflict_do_update(
                constraint="site_issue_tickets_kind_page_key",
                set_={"url": stmt.excluded.url, "app": stmt.excluded.app, "updated_at": now},
            ).returning(SiteIssueTicket.id)
        )
        await db.flush()
        return str(ticket_id)

    async def delete(self, db: AsyncSession, site_id: str, ticket_id: str) -> bool:
        result = await db.execute(
            delete(SiteIssueTicket).where(
                SiteIssueTicket.site_id == site_id, SiteIssueTicket.id == ticket_id
            )
        )
        return bool(result.rowcount)


site_issue_tickets = SiteIssueTicketRepository()
