from typing import Any

from sqlalchemy import ARRAY, ForeignKey, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, EMPTY_TEXT_ARRAY, Base, EntityMixin, SiteScopedMixin


class LocalSuggestion(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_suggestions"
    __table_args__ = (
        UniqueConstraint("site_id", "fingerprint", name="local_suggestions_site_fingerprint_key"),
        Index("local_suggestions_state_idx", "site_id", "state", "created_at"),
    )

    location_id: Mapped[str | None] = mapped_column(
        ForeignKey("local_locations.id", ondelete="SET NULL")
    )
    kind: Mapped[str] = mapped_column(nullable=False, server_default=text("'other'"))
    area: Mapped[str] = mapped_column(nullable=False)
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
