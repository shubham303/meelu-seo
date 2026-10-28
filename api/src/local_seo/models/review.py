from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, Base, EntityMixin, SiteScopedMixin


class LocalReview(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_review"
    __table_args__ = (
        UniqueConstraint("location_id", "gbp_review_id", name="local_review_location_gbp_key"),
        Index("local_review_location_posted_idx", "location_id", "posted_at"),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_location.id", ondelete="CASCADE"), nullable=False
    )
    gbp_review_id: Mapped[str] = mapped_column(nullable=False)
    rating: Mapped[int | None]
    text: Mapped[str | None]
    reviewer: Mapped[str | None]
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply: Mapped[str | None]
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply_draft: Mapped[str | None]
    sentiment: Mapped[str | None]
    topics: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
    labelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
