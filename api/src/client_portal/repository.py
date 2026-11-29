from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from src.client_portal.models.client_account import ClientAccount
from src.client_portal.models.client_file import ClientFile
from src.client_portal.models.client_report import ClientReport
from src.client_portal.schemas import (
    ClientFileRecord,
    ClientReportRecord,
    ClientSummary,
    StoredFile,
)
from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.profile.models.user import User


class ClientAccountRepository:
    ID_PREFIX = "cla"

    async def get_website(self, db: AsyncSession, user_id: str) -> str | None:
        result = await db.execute(
            select(ClientAccount.website).where(ClientAccount.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def set_website(self, db: AsyncSession, user_id: str, website: str | None) -> None:
        row = (
            await db.execute(select(ClientAccount).where(ClientAccount.user_id == user_id))
        ).scalar_one_or_none()
        now = datetime.now(UTC)
        if row is None:
            db.add(
                ClientAccount(
                    id=uid(self.ID_PREFIX),
                    user_id=user_id,
                    website=website,
                    created_at=now,
                    updated_at=now,
                )
            )
        else:
            row.website = website
            row.updated_at = now
        await db.flush()

    async def list_summaries(
        self, db: AsyncSession, excluded_emails: frozenset[str], q: str | None
    ) -> list[ClientSummary]:
        reports = (
            select(
                ClientReport.user_id,
                func.count().label("n"),
                func.max(ClientReport.created_at).label("last"),
            )
            .group_by(ClientReport.user_id)
            .subquery()
        )
        files = (
            select(
                ClientFile.user_id,
                func.count().label("n"),
                func.count().filter(ClientFile.status == "received").label("new"),
            )
            .group_by(ClientFile.user_id)
            .subquery()
        )
        query = (
            select(
                User.id,
                User.email,
                User.name,
                User.created_at,
                ClientAccount.website,
                func.coalesce(reports.c.n, 0),
                reports.c.last,
                func.coalesce(files.c.n, 0),
                func.coalesce(files.c.new, 0),
            )
            .outerjoin(ClientAccount, ClientAccount.user_id == User.id)
            .outerjoin(reports, reports.c.user_id == User.id)
            .outerjoin(files, files.c.user_id == User.id)
            .where(User.is_active.is_(True))
            .order_by(User.created_at.desc())
        )
        if excluded_emails:
            query = query.where(func.lower(User.email).not_in(excluded_emails))
        if q:
            like = f"%{q.lower()}%"
            query = query.where(
                func.lower(User.email).like(like)
                | func.lower(User.name).like(like)
                | func.lower(func.coalesce(ClientAccount.website, "")).like(like)
            )
        rows = (await db.execute(query)).all()
        return [
            ClientSummary(
                user_id=r[0],
                email=r[1],
                name=r[2],
                joined_at=r[3],
                website=r[4],
                reports=r[5],
                last_report_at=r[6],
                files=r[7],
                new_files=r[8],
            )
            for r in rows
        ]


class ClientReportRepository:
    ID_PREFIX = "crp"

    async def list(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ClientReportRecord]:
        query = (
            select(ClientReport)
            .where(ClientReport.user_id == user_id)
            .order_by(ClientReport.created_at.desc(), ClientReport.seq.desc())
        )
        return await PaginationService.paginate_query(
            db, query, paging.page, paging.page_size, ClientReportRecord
        )

    async def get(
        self, db: AsyncSession, user_id: str, report_id: str
    ) -> ClientReportRecord | None:
        row = await self._row(db, user_id, report_id)
        return None if row is None else ClientReportRecord.model_validate(row)

    async def read_file(self, db: AsyncSession, user_id: str, report_id: str) -> StoredFile | None:
        result = await db.execute(
            select(ClientReport)
            .options(undefer(ClientReport.data))
            .where(ClientReport.user_id == user_id, ClientReport.id == report_id)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return StoredFile(file_name=row.file_name, content_type="application/pdf", data=row.data)

    async def create(
        self, db: AsyncSession, user_id: str, values: dict[str, Any]
    ) -> ClientReportRecord:
        now = datetime.now(UTC)
        row = ClientReport(
            id=uid(self.ID_PREFIX), user_id=user_id, created_at=now, updated_at=now, **values
        )
        db.add(row)
        await db.flush()
        return ClientReportRecord.model_validate(row)

    async def update(
        self, db: AsyncSession, user_id: str, report_id: str, values: dict[str, Any]
    ) -> ClientReportRecord | None:
        row = await self._row(db, user_id, report_id)
        if row is None:
            return None
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return ClientReportRecord.model_validate(row)

    async def delete(self, db: AsyncSession, user_id: str, report_id: str) -> bool:
        row = await self._row(db, user_id, report_id)
        if row is None:
            return False
        await db.delete(row)
        await db.flush()
        return True

    async def _row(self, db: AsyncSession, user_id: str, report_id: str) -> ClientReport | None:
        result = await db.execute(
            select(ClientReport).where(
                ClientReport.user_id == user_id, ClientReport.id == report_id
            )
        )
        return result.scalar_one_or_none()


class ClientFileRepository:
    ID_PREFIX = "cfl"

    async def list(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ClientFileRecord]:
        query = (
            select(ClientFile)
            .where(ClientFile.user_id == user_id)
            .order_by(ClientFile.created_at.desc(), ClientFile.seq.desc())
        )
        return await PaginationService.paginate_query(
            db, query, paging.page, paging.page_size, ClientFileRecord
        )

    async def get(self, db: AsyncSession, user_id: str, file_id: str) -> ClientFileRecord | None:
        row = await self._row(db, user_id, file_id)
        return None if row is None else ClientFileRecord.model_validate(row)

    async def read_file(self, db: AsyncSession, user_id: str, file_id: str) -> StoredFile | None:
        result = await db.execute(
            select(ClientFile)
            .options(undefer(ClientFile.data))
            .where(ClientFile.user_id == user_id, ClientFile.id == file_id)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return StoredFile(file_name=row.file_name, content_type=row.content_type, data=row.data)

    async def create(
        self, db: AsyncSession, user_id: str, values: dict[str, Any]
    ) -> ClientFileRecord:
        now = datetime.now(UTC)
        row = ClientFile(
            id=uid(self.ID_PREFIX),
            user_id=user_id,
            status="received",
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return ClientFileRecord.model_validate(row)

    async def update(
        self, db: AsyncSession, user_id: str, file_id: str, values: dict[str, Any]
    ) -> ClientFileRecord | None:
        row = await self._row(db, user_id, file_id)
        if row is None:
            return None
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return ClientFileRecord.model_validate(row)

    async def delete(self, db: AsyncSession, user_id: str, file_id: str) -> bool:
        row = await self._row(db, user_id, file_id)
        if row is None:
            return False
        await db.delete(row)
        await db.flush()
        return True

    async def _row(self, db: AsyncSession, user_id: str, file_id: str) -> ClientFile | None:
        result = await db.execute(
            select(ClientFile).where(ClientFile.user_id == user_id, ClientFile.id == file_id)
        )
        return result.scalar_one_or_none()


client_accounts = ClientAccountRepository()
client_reports = ClientReportRepository()
client_files = ClientFileRepository()
