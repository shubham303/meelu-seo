from typing import Any

from sqlalchemy import ARRAY, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, EMPTY_TEXT_ARRAY, Base, EntityMixin, SiteScopedMixin


class SeoSuggestion(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "seo_suggestions"
    __table_args__ = (
        UniqueConstraint("site_id", "fingerprint", name="seo_suggestions_site_fingerprint_key"),
        Index("seo_suggestions_state_idx", "site_id", "state", "created_at"),
    )

    kind: Mapped[str] = mapped_column(nullable=False, server_default=text("'other'"))
    title: Mapped[str] = mapped_column(nullable=False)
    suggestion: Mapped[str] = mapped_column(nullable=False)
    evidence: Mapped[str] = mapped_column(nullable=False)
    facts: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    urls: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    keyword: Mapped[str | None]
    priority: Mapped[str] = mapped_column(nullable=False, server_default=text("'p2'"))
    state: Mapped[str] = mapped_column(nullable=False, server_default=text("'open'"))
    rejection_reason: Mapped[str | None]
    fingerprint: Mapped[str] = mapped_column(nullable=False)
    ticket_url: Mapped[str | None]
