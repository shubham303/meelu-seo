from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class SiteIssueTicket(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "site_issue_tickets"
    __table_args__ = (
        UniqueConstraint(
            "site_id",
            "kind",
            "page_id",
            name="site_issue_tickets_kind_page_key",
            postgresql_nulls_not_distinct=True,
        ),
    )

    kind: Mapped[str] = mapped_column(nullable=False)
    page_id: Mapped[str | None] = mapped_column(ForeignKey("site_pages.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(nullable=False)
    app: Mapped[str | None]
