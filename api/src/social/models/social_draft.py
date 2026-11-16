from sqlalchemy import ARRAY, Index, Text
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_TEXT_ARRAY, Base, EntityMixin, SiteScopedMixin


class SocialDraft(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "social_drafts"
    __table_args__ = (Index("social_drafts_site_state_idx", "site_id", "state", "updated_at"),)

    network: Mapped[str] = mapped_column(nullable=False)
    text: Mapped[str] = mapped_column(nullable=False)
    links: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    subreddit: Mapped[str | None]
    title: Mapped[str | None]
    reason: Mapped[str | None]
    created_by: Mapped[str] = mapped_column(nullable=False, server_default=sql_text("'user'"))
    state: Mapped[str] = mapped_column(nullable=False, server_default=sql_text("'draft'"))
    post_url: Mapped[str | None]
