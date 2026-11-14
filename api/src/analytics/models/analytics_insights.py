from datetime import date
from typing import Any

from sqlalchemy import Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, Base, EntityMixin, SiteScopedMixin


class AnalyticsInsight(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "analytics_insights"
    __table_args__ = (
        UniqueConstraint("site_id", "fingerprint", name="analytics_insights_site_fingerprint_key"),
        Index("analytics_insights_site_idx", "site_id", "created_at"),
    )

    agent_key: Mapped[str] = mapped_column(nullable=False)
    kind: Mapped[str] = mapped_column(nullable=False)
    area: Mapped[str] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(nullable=False)
    body: Mapped[str] = mapped_column(nullable=False)
    how: Mapped[str] = mapped_column(nullable=False)
    confidence: Mapped[str] = mapped_column(nullable=False)
    metric: Mapped[str] = mapped_column(nullable=False)
    period: Mapped[str] = mapped_column(nullable=False)
    event: Mapped[str | None]
    event_date: Mapped[date | None]
    facts: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    fingerprint: Mapped[str] = mapped_column(nullable=False)
    state: Mapped[str] = mapped_column(nullable=False, server_default=text("'new'"))
    suggestion_ref: Mapped[str | None]
