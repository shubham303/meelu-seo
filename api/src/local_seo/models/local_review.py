from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalReview(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_reviews"
    __table_args__ = (
        UniqueConstraint("location_id", "review_name", name="local_reviews_location_review_key"),
        Index("local_reviews_location_posted_idx", "location_id", "posted_at"),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_locations.id", ondelete="CASCADE"), nullable=False
    )
    review_name: Mapped[str] = mapped_column(nullable=False)
    rating: Mapped[int | None]
    text: Mapped[str | None]
    reviewer: Mapped[str | None]
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply: Mapped[str | None]
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply_draft: Mapped[str | None]
