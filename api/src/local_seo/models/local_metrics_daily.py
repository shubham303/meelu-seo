from datetime import date

from sqlalchemy import Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalMetricsDaily(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_metrics_daily"
    __table_args__ = (
        UniqueConstraint("location_id", "day", name="local_metrics_daily_location_day_key"),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_locations.id", ondelete="CASCADE"), nullable=False
    )
    day: Mapped[date] = mapped_column(Date, nullable=False)
    impressions_desktop_maps: Mapped[int | None]
    impressions_desktop_search: Mapped[int | None]
    impressions_mobile_maps: Mapped[int | None]
    impressions_mobile_search: Mapped[int | None]
    calls: Mapped[int | None]
    directions: Mapped[int | None]
    website_clicks: Mapped[int | None]
    conversations: Mapped[int | None]
    bookings: Mapped[int | None]
