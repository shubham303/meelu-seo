from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, EMPTY_JSON_OBJECT, Base, EntityMixin, SiteScopedMixin


class LocalScan(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_scan"
    __table_args__ = (
        Index("local_scan_location_idx", "location_id", "seq"),
        Index("local_scan_keyword_idx", "keyword_id", "seq"),
        Index(
            "local_scan_one_active_per_keyword",
            "location_id",
            "keyword",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
    )

    location_id: Mapped[str] = mapped_column(
        ForeignKey("local_location.id", ondelete="CASCADE"), nullable=False
    )
    keyword_id: Mapped[str | None] = mapped_column(
        ForeignKey("local_keyword.id", ondelete="SET NULL")
    )
    keyword: Mapped[str] = mapped_column(nullable=False)
    grid: Mapped[int] = mapped_column(nullable=False)
    spacing_m: Mapped[int] = mapped_column(nullable=False)
    center_lat: Mapped[float] = mapped_column(nullable=False)
    center_lng: Mapped[float] = mapped_column(nullable=False)
    zoom: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(nullable=False, server_default=text("'queued'"))
    progress: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT)
    trigger: Mapped[str] = mapped_column(nullable=False)
    skip_cache: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    from_cache: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    cost_micros: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("0"))
    arp: Mapped[float | None]
    atrp: Mapped[float | None]
    solv: Mapped[float | None]
    found_points: Mapped[int | None]
    own_ranks: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None]
