from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_OBJECT, Base, EntityMixin, SiteScopedMixin


class LocalIssue(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_issue"
    __table_args__ = (
        UniqueConstraint("location_id", "kind", name="local_issue_location_kind_key"),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_location.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(nullable=False)
    severity: Mapped[str] = mapped_column(nullable=False)
    detail: Mapped[str] = mapped_column(nullable=False)
    evidence: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT)
    state: Mapped[str] = mapped_column(nullable=False, server_default=text("'open'"))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
