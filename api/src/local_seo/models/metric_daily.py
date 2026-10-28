from datetime import date

from sqlalchemy import Date, ForeignKey, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalMetricDaily(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_metric_daily"
    __table_args__ = (
        UniqueConstraint("location_id", "day", name="local_metric_daily_location_day_key"),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_location.id", ondelete="CASCADE"), nullable=False
    )
    day: Mapped[date] = mapped_column(Date, nullable=False)
    impressions_desktop_maps: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    impressions_desktop_search: Mapped[int] = mapped_column(
        nullable=False, server_default=text("0")
    )
    impressions_mobile_maps: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    impressions_mobile_search: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    calls: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    directions: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    website_clicks: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    messages: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
    bookings: Mapped[int] = mapped_column(nullable=False, server_default=text("0"))
