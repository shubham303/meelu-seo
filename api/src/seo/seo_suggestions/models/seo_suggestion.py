from sqlalchemy import ARRAY, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_TEXT_ARRAY, Base, EntityMixin, SiteScopedMixin


class SeoSuggestion(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "seo_suggestions"
    __table_args__ = (
        Index("seo_suggestions_state_idx", "site_id", "state", "created_at"),
        Index("seo_suggestions_report_idx", "report_id"),
    )

    title: Mapped[str] = mapped_column(nullable=False)
    suggestion: Mapped[str] = mapped_column(nullable=False)
    evidence: Mapped[str] = mapped_column(nullable=False)
    urls: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    keyword: Mapped[str | None]
    priority: Mapped[str] = mapped_column(nullable=False, server_default=text("'p2'"))
    state: Mapped[str] = mapped_column(nullable=False, server_default=text("'open'"))
    rejection_reason: Mapped[str | None]
    report_id: Mapped[str | None] = mapped_column(ForeignKey("reports.id", ondelete="SET NULL"))
