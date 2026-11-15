from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class SiteAgentRun(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "site_agent_runs"
    __table_args__ = (
        Index("site_agent_runs_site_idx", "site_id", "seq"),
        Index("site_agent_runs_agent_idx", "site_id", "agent_key", "seq"),
        Index("site_agent_runs_status_idx", "status", "seq"),
        Index(
            "site_agent_runs_open_idx",
            "site_id",
            "agent_key",
            unique=True,
            postgresql_where=text("status in ('queued', 'running', 'waiting')"),
        ),
    )

    agent_key: Mapped[str] = mapped_column(nullable=False)
    definition_version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(nullable=False, server_default=text("'queued'"))
    skip_reason: Mapped[str | None]
    summary: Mapped[str | None]
    step: Mapped[str | None]
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    tokens_in: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    tokens_out: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    error: Mapped[str | None]
