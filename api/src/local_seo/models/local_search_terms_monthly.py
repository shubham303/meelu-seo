from datetime import date

from sqlalchemy import Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalSearchTermsMonthly(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_search_terms_monthly"
    __table_args__ = (
        UniqueConstraint(
            "location_id", "month", "term", name="local_search_terms_monthly_location_term_key"
        ),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_locations.id", ondelete="CASCADE"), nullable=False
    )
    month: Mapped[date] = mapped_column(Date, nullable=False)
    term: Mapped[str] = mapped_column(nullable=False)
    impressions: Mapped[int | None]
    below_threshold: Mapped[int | None]
