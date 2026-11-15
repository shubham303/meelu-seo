from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import Base


class AccountSubscription(Base):
    __tablename__ = "account_subscriptions"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    plan: Mapped[str] = mapped_column(nullable=False, server_default=text("'free'"))
    period: Mapped[str | None]
    status: Mapped[str] = mapped_column(nullable=False, server_default=text("'none'"))
    dodo_subscription_id: Mapped[str | None] = mapped_column(unique=True)
    dodo_customer_id: Mapped[str | None]
    current_period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    scheduled_plan: Mapped[str | None]
    scheduled_period: Mapped[str | None]
    plan_credits_micros: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    extra_credits_micros: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    settled_usage_micros: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    dodo_event_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
