from sqlalchemy import ForeignKey, Index, Integer, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin


class ClientReport(EntityMixin, Base):
    __tablename__ = "client_reports"
    __table_args__ = (Index("client_reports_user_idx", "user_id", "created_at"),)

    title: Mapped[str] = mapped_column(nullable=False)
    kind: Mapped[str] = mapped_column(nullable=False)
    file_name: Mapped[str] = mapped_column(nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
    shared_by: Mapped[str | None] = mapped_column(ForeignKey("user.id", ondelete="SET NULL"))
