import re

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.admin.service import admin_emails
from src.client_portal.repository import client_accounts, client_files, client_reports
from src.client_portal.schemas import (
    ClientFileResponse,
    ClientReportRecord,
    ClientReportResponse,
    ClientSummary,
    PortalMe,
    ReportKind,
    StoredFile,
)
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.profile.repository import users

MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_NOTE_CHARS = 2000
MAX_TITLE_CHARS = 120
PDF_MAGIC = b"%PDF-"
SAFE_NAME = re.compile(r"[^\w.\- ()]+")


def clean_name(raw: str | None, fallback: str) -> str:
    name = SAFE_NAME.sub("_", (raw or "").replace("\\", "/").split("/")[-1]).strip(" ._")
    return name[:180] or fallback


def clean_website(raw: str | None) -> str | None:
    value = (raw or "").strip().lower()
    value = re.sub(r"^https?://", "", value).split("/")[0]
    return value or None


def check_size(data: bytes) -> None:
    if not data:
        raise HTTPException(422, "The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(413, "Files can be up to 25 MB each.")


class ClientPortalService:
    async def me(self, db: AsyncSession, user_id: str) -> PortalMe:
        user = await users.get(db, user_id)
        if user is None:
            raise HTTPException(404, "Not found")
        website = await client_accounts.get_website(db, user_id)
        return PortalMe(email=user.email, name=user.name, website=website)

    async def list_reports(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ClientReportResponse]:
        page = await client_reports.list(db, user_id, paging)
        names = await self._names(db, {r.shared_by for r in page.data if r.shared_by})
        return PaginatedApiResponse[ClientReportResponse](
            data=[self._report(r, names) for r in page.data], pagination=page.pagination
        )

    async def report(self, db: AsyncSession, user_id: str, report_id: str) -> ClientReportResponse:
        record = await client_reports.get(db, user_id, report_id)
        if record is None:
            raise HTTPException(404, "Not found")
        names = await self._names(db, {record.shared_by} if record.shared_by else set())
        return self._report(record, names)

    async def report_file(self, db: AsyncSession, user_id: str, report_id: str) -> StoredFile:
        stored = await client_reports.read_file(db, user_id, report_id)
        if stored is None:
            raise HTTPException(404, "Not found")
        return stored

    async def list_files(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ClientFileResponse]:
        page = await client_files.list(db, user_id, paging)
        return PaginatedApiResponse[ClientFileResponse](
            data=[ClientFileResponse.model_validate(f) for f in page.data],
            pagination=page.pagination,
        )

    async def upload_file(
        self,
        db: AsyncSession,
        user_id: str,
        data: bytes,
        content_type: str | None,
        file_name: str | None,
        note: str | None,
    ) -> ClientFileResponse:
        check_size(data)
        text = (note or "").strip()
        if len(text) > MAX_NOTE_CHARS:
            raise HTTPException(422, f"Keep the note under {MAX_NOTE_CHARS} characters.")
        record = await client_files.create(
            db,
            user_id,
            {
                "file_name": clean_name(file_name, "file"),
                "content_type": (content_type or "application/octet-stream")[:200],
                "byte_size": len(data),
                "note": text or None,
                "data": data,
            },
        )
        return ClientFileResponse.model_validate(record)

    async def file_data(self, db: AsyncSession, user_id: str, file_id: str) -> StoredFile:
        stored = await client_files.read_file(db, user_id, file_id)
        if stored is None:
            raise HTTPException(404, "Not found")
        return stored

    async def delete_file(self, db: AsyncSession, user_id: str, file_id: str) -> str:
        record = await client_files.get(db, user_id, file_id)
        if record is None:
            raise HTTPException(404, "Not found")
        if record.status != "received":
            raise HTTPException(409, "Your team has already opened this file, so it stays.")
        await client_files.delete(db, user_id, file_id)
        return file_id

    async def clients(self, db: AsyncSession, q: str | None) -> list[ClientSummary]:
        return await client_accounts.list_summaries(db, admin_emails(), (q or "").strip() or None)

    async def set_website(self, db: AsyncSession, client_id: str, website: str | None) -> PortalMe:
        await self._client(db, client_id)
        await client_accounts.set_website(db, client_id, clean_website(website))
        return await self.me(db, client_id)

    async def share_report(
        self,
        db: AsyncSession,
        admin_id: str,
        client_id: str,
        title: str,
        kind: ReportKind,
        data: bytes,
        file_name: str | None,
    ) -> ClientReportResponse:
        await self._client(db, client_id)
        check_size(data)
        if not data.startswith(PDF_MAGIC):
            raise HTTPException(422, "Reports must be PDF files.")
        name = title.strip()
        if not name or len(name) > MAX_TITLE_CHARS:
            raise HTTPException(422, f"Give the report a title under {MAX_TITLE_CHARS} characters.")
        record = await client_reports.create(
            db,
            client_id,
            {
                "title": name,
                "kind": kind,
                "file_name": clean_name(file_name, "report.pdf"),
                "byte_size": len(data),
                "data": data,
                "shared_by": admin_id,
            },
        )
        names = await self._names(db, {admin_id})
        return self._report(record, names)

    async def delete_report(self, db: AsyncSession, client_id: str, report_id: str) -> str:
        if not await client_reports.delete(db, client_id, report_id):
            raise HTTPException(404, "Not found")
        return report_id

    async def set_file_status(
        self, db: AsyncSession, client_id: str, file_id: str, status: str
    ) -> ClientFileResponse:
        record = await client_files.update(db, client_id, file_id, {"status": status})
        if record is None:
            raise HTTPException(404, "Not found")
        return ClientFileResponse.model_validate(record)

    async def _client(self, db: AsyncSession, client_id: str) -> None:
        if await users.get(db, client_id) is None:
            raise HTTPException(404, "No such client.")

    async def _names(self, db: AsyncSession, user_ids: set[str]) -> dict[str, str]:
        names: dict[str, str] = {}
        for user_id in user_ids:
            user = await users.get(db, user_id)
            if user is not None:
                names[user_id] = user.name or user.email.split("@")[0]
        return names

    def _report(self, record: ClientReportRecord, names: dict[str, str]) -> ClientReportResponse:
        return ClientReportResponse(
            id=record.id,
            title=record.title,
            kind=record.kind,
            file_name=record.file_name,
            byte_size=record.byte_size,
            shared_by_name=names.get(record.shared_by or ""),
            created_at=record.created_at,
        )


client_portal_service = ClientPortalService()
