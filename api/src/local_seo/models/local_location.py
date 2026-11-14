from datetime import datetime

from sqlalchemy import ARRAY, Boolean, DateTime, ForeignKey, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import (
    EMPTY_JSON_ARRAY,
    EMPTY_JSON_OBJECT,
    EMPTY_TEXT_ARRAY,
    Base,
    EntityMixin,
    SiteScopedMixin,
)


class LocalLocation(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_locations"
    __table_args__ = (
        UniqueConstraint("site_id", "location_name", name="local_locations_site_location_key"),
        Index("local_locations_site_idx", "site_id", "seq"),
    )

    connection_id: Mapped[str | None] = mapped_column(
        ForeignKey("connected_app.id", ondelete="SET NULL")
    )
    account_name: Mapped[str] = mapped_column(nullable=False)
    location_name: Mapped[str] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(nullable=False)
    primary_category: Mapped[str | None]
    primary_category_id: Mapped[str | None]
    additional_categories: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    phone: Mapped[str | None]
    additional_phones: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=EMPTY_TEXT_ARRAY
    )
    website_uri: Mapped[str | None]
    address: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT)
    address_text: Mapped[str | None]
    region_code: Mapped[str | None]
    language_code: Mapped[str | None]
    lat: Mapped[float | None]
    lng: Mapped[float | None]
    service_area: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT
    )
    regular_hours: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT
    )
    special_hours: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT
    )
    description: Mapped[str | None]
    services: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
    open_status: Mapped[str | None]
    place_id: Mapped[str | None]
    maps_uri: Mapped[str | None]
    new_review_uri: Mapped[str | None]
    profile: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT)
    average_rating: Mapped[float | None]
    review_count: Mapped[int | None]
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_error: Mapped[str | None]
    reviews_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metrics_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    auto_reply: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
