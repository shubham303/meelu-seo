from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalPost(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_posts"
    __table_args__ = (Index("local_posts_location_idx", "location_id", "posted_at"),)

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_locations.id", ondelete="CASCADE"), nullable=False
    )
    post_name: Mapped[str | None]
    summary: Mapped[str] = mapped_column(nullable=False)
    action_type: Mapped[str | None]
    action_url: Mapped[str | None]
    state: Mapped[str | None]
    search_url: Mapped[str | None]
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
