from typing import Any

from pydantic import field_validator

from src.core.schemas import EntityModel, JsDateTime, RequestModel


def _http_url(value: Any) -> str:
    cleaned = ("" if value is None else str(value)).strip()
    if not cleaned.startswith(("http://", "https://")):
        raise ValueError("`url` must be the full link to the ticket, starting with https://.")
    return cleaned


class TicketSaveRequest(RequestModel):
    kind: str
    url: str
    page_url: str | None = None
    app: str | None = None

    @field_validator("kind", mode="before")
    @classmethod
    def _kind(cls, value: Any) -> str:
        cleaned = ("" if value is None else str(value)).strip()
        if not cleaned:
            raise ValueError("`kind` cannot be blank.")
        return cleaned

    @field_validator("url", mode="before")
    @classmethod
    def _url(cls, value: Any) -> str:
        return _http_url(value)

    @field_validator("page_url", "app", mode="before")
    @classmethod
    def _optional(cls, value: Any) -> str | None:
        cleaned = ("" if value is None else str(value)).strip()
        return cleaned or None


class TicketRecord(EntityModel):
    id: str
    site_id: str
    kind: str
    page_id: str | None = None
    page_url: str | None = None
    url: str
    app: str | None = None
    created_at: JsDateTime
    updated_at: JsDateTime


class TicketDeleted(EntityModel):
    id: str
    deleted: bool = True
