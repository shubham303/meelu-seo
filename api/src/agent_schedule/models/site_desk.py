from sqlalchemy import Boolean, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class SiteDesk(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "site_desks"
    __table_args__ = (UniqueConstraint("site_id", "desk", name="site_desks_site_desk_key"),)

    desk: Mapped[str] = mapped_column(nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
