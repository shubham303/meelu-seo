from sqlalchemy import Index, Integer, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin


class ClientFile(EntityMixin, Base):
    __tablename__ = "client_files"
    __table_args__ = (Index("client_files_user_idx", "user_id", "created_at"),)

    file_name: Mapped[str] = mapped_column(nullable=False)
    content_type: Mapped[str] = mapped_column(nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None]
    status: Mapped[str] = mapped_column(nullable=False, server_default="received")
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
