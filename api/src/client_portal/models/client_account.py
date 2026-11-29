from sqlalchemy import Index
from sqlalchemy.orm import Mapped

from src.core.orm import Base, EntityMixin


class ClientAccount(EntityMixin, Base):
    __tablename__ = "client_accounts"
    __table_args__ = (Index("client_accounts_user_idx", "user_id", unique=True),)

    website: Mapped[str | None]
