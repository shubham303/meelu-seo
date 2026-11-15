from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base, EntityMixin


class CreditGrant(EntityMixin, Base):
    __tablename__ = "credit_grants"
    __table_args__ = (
        UniqueConstraint("user_id", "ref", name="credit_grants_user_ref_key"),
        Index("credit_grants_user_idx", "user_id", "seq"),
    )

    kind: Mapped[str] = mapped_column(nullable=False)
    ref: Mapped[str] = mapped_column(nullable=False)
    credits: Mapped[int] = mapped_column(BigInteger, nullable=False)
    capped_credits: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    plan: Mapped[str | None]
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None]
