from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, Integer
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TEXT
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import (
    EMPTY_JSON_ARRAY,
    EMPTY_TEXT_ARRAY,
    Base,
    EntityMixin,
    SiteScopedMixin,
)


class SitePageVersion(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "site_page_versions"
    __table_args__ = (
        Index("site_page_versions_page_idx", "page_id", "captured_at"),
        Index("site_page_versions_site_captured_idx", "site_id", "captured_at"),
        Index("site_page_versions_url_idx", "site_id", "url", "captured_at"),
        Index(
            "site_page_versions_changed_fields_idx",
            "changed_fields",
            postgresql_using="gin",
        ),
    )

    page_id: Mapped[str | None] = mapped_column(ForeignKey("site_pages.id", ondelete="SET NULL"))
    url: Mapped[str] = mapped_column(nullable=False)
    crawl_job_id: Mapped[str | None] = mapped_column(
        ForeignKey("site_crawl_jobs.id", ondelete="SET NULL")
    )
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    changed_fields: Mapped[list[str]] = mapped_column(
        ARRAY(TEXT), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    status: Mapped[int | None] = mapped_column(Integer)
    content_hash: Mapped[str | None]
    title: Mapped[str | None]
    meta_description: Mapped[str | None]
    h1: Mapped[list[str]] = mapped_column(
        ARRAY(TEXT), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    headings: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    canonical: Mapped[str | None]
    robots_directives: Mapped[str | None]
    redirect_final: Mapped[str | None]
    schema_types: Mapped[list[str]] = mapped_column(
        ARRAY(TEXT), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    word_count: Mapped[int | None] = mapped_column(Integer)
    body_text: Mapped[str | None]
    static_body_text: Mapped[str | None]
    internal_link_urls: Mapped[list[str]] = mapped_column(
        ARRAY(TEXT), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
