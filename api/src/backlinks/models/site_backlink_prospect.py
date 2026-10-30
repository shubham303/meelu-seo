from sqlalchemy import Boolean, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class SiteBacklinkProspect(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "site_backlink_prospects"
    __table_args__ = (
        UniqueConstraint("site_id", "domain", name="site_backlink_prospects_key"),
        Index("site_backlink_prospects_site_idx", "site_id", "created_at"),
    )

    domain: Mapped[str] = mapped_column(nullable=False)
    page_url: Mapped[str | None]
    note: Mapped[str | None]
    dismissed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
