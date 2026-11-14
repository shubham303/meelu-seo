from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalProfileChange(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_profile_changes"
    __table_args__ = (Index("local_profile_changes_location_idx", "location_id", "changed_at"),)

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_locations.id", ondelete="CASCADE"), nullable=False
    )
    field: Mapped[str] = mapped_column(nullable=False)
    before: Mapped[object | None] = mapped_column(JSONB)
    after: Mapped[object | None] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
