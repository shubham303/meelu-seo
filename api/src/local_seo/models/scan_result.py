from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin, SiteScopedMixin


class LocalScanResult(EntityMixin, SiteScopedMixin, Base):
    __tablename__ = "local_scan_result"
    __table_args__ = (
        Index("local_scan_result_scan_idx", "scan_id", "row", "col", "rank"),
        Index("local_scan_result_place_idx", "site_id", "place_id"),
    )

    scan_id: Mapped[str] = mapped_column(
        ForeignKey("local_scan.id", ondelete="CASCADE"), nullable=False
    )
    row: Mapped[int] = mapped_column(nullable=False)
    col: Mapped[int] = mapped_column(nullable=False)
    lat: Mapped[float] = mapped_column(nullable=False)
    lng: Mapped[float] = mapped_column(nullable=False)
    rank: Mapped[int] = mapped_column(nullable=False)
    place_id: Mapped[str | None]
    cid: Mapped[str | None]
    title: Mapped[str] = mapped_column(nullable=False)
    category: Mapped[str | None]
    rating: Mapped[float | None]
    votes: Mapped[int | None]
    domain: Mapped[str | None]
    is_own: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
