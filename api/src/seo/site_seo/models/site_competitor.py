from sqlalchemy import Index, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class SiteCompetitor(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "site_competitors"
    __table_args__ = (
        UniqueConstraint("site_id", "domain", name="site_competitors_key"),
        Index("site_competitors_site_idx", "site_id", "created_at"),
    )

    domain: Mapped[str] = mapped_column(nullable=False)
    domain_rank: Mapped[int | None] = mapped_column(Integer)
