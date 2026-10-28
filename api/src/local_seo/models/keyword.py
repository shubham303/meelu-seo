from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalKeyword(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_keyword"
    __table_args__ = (
        UniqueConstraint("location_id", "text", name="local_keyword_location_text_key"),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_location.id", ondelete="CASCADE"), nullable=False
    )
    text: Mapped[str] = mapped_column(nullable=False)
    enabled: Mapped[bool] = mapped_column(nullable=False, server_default=sql_text("true"))
    importance: Mapped[str | None]
    importance_reason: Mapped[str | None]
    probe_rank: Mapped[int | None]
    probed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
