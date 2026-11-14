from datetime import datetime

from sqlalchemy import ARRAY, DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_TEXT_ARRAY, Base, EntityMixin, SiteScopedMixin


class SocialTwitterPost(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "social_twitter_posts"
    __table_args__ = (
        UniqueConstraint("site_id", "tweet_id", name="social_twitter_posts_tweet_key"),
        Index("social_twitter_posts_site_idx", "site_id", "posted_at"),
    )

    connection_id: Mapped[str | None] = mapped_column(
        ForeignKey("connected_app.id", ondelete="SET NULL")
    )
    account_label: Mapped[str | None]
    tweet_id: Mapped[str | None]
    text: Mapped[str] = mapped_column(nullable=False)
    url: Mapped[str | None]
    links: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    impressions: Mapped[int | None] = mapped_column(Integer)
    likes: Mapped[int | None] = mapped_column(Integer)
    comments: Mapped[int | None] = mapped_column(Integer)
    reposts: Mapped[int | None] = mapped_column(Integer)
    quotes: Mapped[int | None] = mapped_column(Integer)
    bookmarks: Mapped[int | None] = mapped_column(Integer)
    metrics_refreshed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metrics_error: Mapped[str | None]
