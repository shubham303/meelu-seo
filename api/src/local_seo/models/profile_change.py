from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalProfileChange(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_profile_change"
    __table_args__ = (Index("local_profile_change_location_idx", "location_id", "seq"),)

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_location.id", ondelete="CASCADE"), nullable=False
    )
    field: Mapped[str] = mapped_column(nullable=False)
    before: Mapped[object | None] = mapped_column(JSONB)
    after: Mapped[object | None] = mapped_column(JSONB)
    made_by: Mapped[str] = mapped_column(nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
