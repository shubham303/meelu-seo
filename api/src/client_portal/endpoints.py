from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.admin.endpoints import require_admin
from src.auth import current_user_id
from src.client_portal.schemas import (
    ClientFileResponse,
    ClientFileStatusRequest,
    ClientReportResponse,
    ClientSummary,
    ClientUpdateRequest,
    PortalMe,
    ReportKind,
    StoredFile,
)
from src.client_portal.service import client_portal_service
from src.core.database import get_db
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.core.pagination.utils import get_pagination_params

router = APIRouter()


def file_response(stored: StoredFile, disposition: Literal["inline", "attachment"]) -> Response:
    return Response(
        content=stored.data,
        headers={
            "content-type": stored.content_type,
            "content-length": str(len(stored.data)),
            "content-disposition": f"{disposition}; filename*=UTF-8''{quote(stored.file_name)}",
            "cache-control": "private, no-store",
            "x-content-type-options": "nosniff",
        },
    )


def disposition_param(download: bool = Query(False)) -> Literal["inline", "attachment"]:
    return "attachment" if download else "inline"


@router.get("/portal/me")
async def portal_me(
    db: AsyncSession = Depends(get_db), user_id: str = Depends(current_user_id)
) -> PortalMe:
    return await client_portal_service.me(db, user_id)


@router.get("/portal/reports")
async def list_reports(
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ClientReportResponse]:
    return await client_portal_service.list_reports(db, user_id, paging)


@router.get("/portal/reports/{report_id}")
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> ClientReportResponse:
    return await client_portal_service.report(db, user_id, report_id)


@router.get("/portal/reports/{report_id}/file")
async def report_file(
    report_id: str,
    disposition: Literal["inline", "attachment"] = Depends(disposition_param),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> Response:
    stored = await client_portal_service.report_file(db, user_id, report_id)
    return file_response(stored, disposition)


@router.get("/portal/files")
async def list_files(
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ClientFileResponse]:
    return await client_portal_service.list_files(db, user_id, paging)


@router.post("/portal/files", status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    note: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> ClientFileResponse:
    return await client_portal_service.upload_file(
        db, user_id, await file.read(), file.content_type, file.filename, note
    )


@router.get("/portal/files/{file_id}/file")
async def download_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> Response:
    stored = await client_portal_service.file_data(db, user_id, file_id)
    return file_response(stored, "attachment")


@router.delete("/portal/files/{file_id}")
async def delete_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(current_user_id),
) -> dict:
    return {"id": await client_portal_service.delete_file(db, user_id, file_id), "deleted": True}


@router.get("/admin/clients", dependencies=[Depends(require_admin)])
async def list_clients(
    q: str | None = Query(None, max_length=200), db: AsyncSession = Depends(get_db)
) -> list[ClientSummary]:
    return await client_portal_service.clients(db, q)


@router.get("/admin/clients/{client_id}", dependencies=[Depends(require_admin)])
async def get_client(client_id: str, db: AsyncSession = Depends(get_db)) -> PortalMe:
    return await client_portal_service.me(db, client_id)


@router.patch("/admin/clients/{client_id}", dependencies=[Depends(require_admin)])
async def update_client(
    client_id: str, body: ClientUpdateRequest, db: AsyncSession = Depends(get_db)
) -> PortalMe:
    return await client_portal_service.set_website(db, client_id, body.website)


@router.get("/admin/clients/{client_id}/reports", dependencies=[Depends(require_admin)])
async def client_reports(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ClientReportResponse]:
    return await client_portal_service.list_reports(db, client_id, paging)


@router.post("/admin/clients/{client_id}/reports", status_code=201)
async def share_report(
    client_id: str,
    file: UploadFile = File(...),
    title: str = Form(...),
    kind: ReportKind = Form("monthly"),
    db: AsyncSession = Depends(get_db),
    admin_id: str = Depends(require_admin),
) -> ClientReportResponse:
    return await client_portal_service.share_report(
        db, admin_id, client_id, title, kind, await file.read(), file.filename
    )


@router.get(
    "/admin/clients/{client_id}/reports/{report_id}/file", dependencies=[Depends(require_admin)]
)
async def client_report_file(
    client_id: str,
    report_id: str,
    disposition: Literal["inline", "attachment"] = Depends(disposition_param),
    db: AsyncSession = Depends(get_db),
) -> Response:
    stored = await client_portal_service.report_file(db, client_id, report_id)
    return file_response(stored, disposition)


@router.delete(
    "/admin/clients/{client_id}/reports/{report_id}", dependencies=[Depends(require_admin)]
)
async def delete_report(client_id: str, report_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    deleted = await client_portal_service.delete_report(db, client_id, report_id)
    return {"id": deleted, "deleted": True}


@router.get("/admin/clients/{client_id}/files", dependencies=[Depends(require_admin)])
async def client_files(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    paging: PaginationParams = Depends(get_pagination_params),
) -> PaginatedApiResponse[ClientFileResponse]:
    return await client_portal_service.list_files(db, client_id, paging)


@router.get(
    "/admin/clients/{client_id}/files/{file_id}/file", dependencies=[Depends(require_admin)]
)
async def client_file_download(
    client_id: str, file_id: str, db: AsyncSession = Depends(get_db)
) -> Response:
    stored = await client_portal_service.file_data(db, client_id, file_id)
    return file_response(stored, "attachment")


@router.patch("/admin/clients/{client_id}/files/{file_id}", dependencies=[Depends(require_admin)])
async def client_file_status(
    client_id: str,
    file_id: str,
    body: ClientFileStatusRequest,
    db: AsyncSession = Depends(get_db),
) -> ClientFileResponse:
    return await client_portal_service.set_file_status(db, client_id, file_id, body.status)
