from typing import Literal

from pydantic import Field

from src.core.schemas import EntityModel, JsDateTime, RequestModel

ReportKind = Literal["monthly", "audit", "update"]
FileStatus = Literal["received", "seen", "used"]


class ClientReportRecord(EntityModel):
    id: str
    user_id: str
    title: str
    kind: str
    file_name: str
    byte_size: int
    shared_by: str | None = None
    created_at: JsDateTime


class ClientReportResponse(EntityModel):
    id: str
    title: str
    kind: str
    file_name: str
    byte_size: int
    shared_by_name: str | None = None
    created_at: JsDateTime


class ClientFileRecord(EntityModel):
    id: str
    user_id: str
    file_name: str
    content_type: str
    byte_size: int
    note: str | None = None
    status: str
    created_at: JsDateTime


class ClientFileResponse(EntityModel):
    keep_null = frozenset({"note"})

    id: str
    file_name: str
    content_type: str
    byte_size: int
    note: str | None = None
    status: str
    created_at: JsDateTime


class StoredFile(EntityModel):
    file_name: str
    content_type: str
    data: bytes


class PortalMe(EntityModel):
    keep_null = frozenset({"website"})

    email: str
    name: str
    website: str | None = None


class ClientSummary(EntityModel):
    keep_null = frozenset({"website", "lastReportAt"})

    user_id: str
    email: str
    name: str
    website: str | None = None
    reports: int
    files: int
    new_files: int
    last_report_at: JsDateTime | None = None
    joined_at: JsDateTime


class ClientUpdateRequest(RequestModel):
    website: str | None = Field(None, max_length=253)


class ClientFileStatusRequest(RequestModel):
    status: FileStatus
