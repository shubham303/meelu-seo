from typing import Any

from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.orm import EMPTY_JSON_ARRAY, EMPTY_JSON_OBJECT, Base, EntityMixin


class AgentTask(EntityMixin, Base):
    __tablename__ = "agent_task"
    __table_args__ = (Index("agent_task_user_idx", "user_id", "created_at"),)

    site_id: Mapped[str | None] = mapped_column(ForeignKey("site.id", ondelete="CASCADE"))
    task_key: Mapped[str | None]
    title: Mapped[str] = mapped_column(nullable=False)
    action: Mapped[str] = mapped_column(nullable=False)
    empty_hint: Mapped[str] = mapped_column(nullable=False, server_default=text("''"))
    draft: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_OBJECT
    )
    params: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    suggestions: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY
    )
    is_global: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    auto_start: Mapped[str | None]
    prompt_surface: Mapped[str | None]
    status: Mapped[str] = mapped_column(nullable=False, server_default=text("'idle'"))
    done: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    sdk_session_id: Mapped[str | None]
    items: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, server_default=EMPTY_JSON_ARRAY)
