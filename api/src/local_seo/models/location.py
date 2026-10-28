from datetime import datetime

from sqlalchemy import DateTime, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, EMPTY_JSON_OBJECT, Base, EntityMixin, SiteScopedMixin


class LocalLocation(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_location"
    __table_args__ = (
        UniqueConstraint("site_id", "gbp_name", name="local_location_site_gbp_key"),
        Index("local_location_site_idx", "site_id", "seq"),
    )

    gbp_name: Mapped[str] = mapped_column(nullable=False)
    place_id: Mapped[str | None]
    cid: Mapped[str | None]
    title: Mapped[str] = mapped_column(nullable=False)
    primary_category: Mapped[str | None]
    additional_categories: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    address: Mapped[str | None]
    lat: Mapped[float | None]
    lng: Mapped[float | None]
    is_service_area: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    service_area: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    phone: Mapped[str | None]
    website_uri: Mapped[str | None]
    description: Mapped[str | None]
    hours: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
    special_hours: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    attributes: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
    services: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
    profile_state: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT
    )
    scan_center_lat: Mapped[float | None]
    scan_center_lng: Mapped[float | None]
    scan_grid: Mapped[int] = mapped_column(nullable=False, server_default=text("7"))
    scan_spacing_m: Mapped[int] = mapped_column(nullable=False, server_default=text("1000"))
    scan_schedule: Mapped[str] = mapped_column(
        nullable=False, server_default=text("'every_15_days'")
    )
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviews_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
