"""drop analytics chats

Revision ID: ccf6df7f56e8
Revises: a7d3e9b5c1f2
Create Date: 2026-11-15 04:56:04.772499

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "ccf6df7f56e8"
down_revision = "a7d3e9b5c1f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index(op.f("analytics_chat_messages_chat_idx"), table_name="analytics_chat_messages")
    op.drop_table("analytics_chat_messages")
    op.drop_index(op.f("analytics_chats_site_idx"), table_name="analytics_chats")
    op.drop_table("analytics_chats")


def downgrade() -> None:
    op.create_table(
        "analytics_chats",
        sa.Column("title", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("sdk_session_id", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column("id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("user_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column(
            "seq",
            sa.BIGINT(),
            sa.Identity(
                always=False,
                start=1,
                increment=1,
                minvalue=1,
                maxvalue=9223372036854775807,
                cycle=False,
                cache=1,
            ),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column("site_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.ForeignKeyConstraint(
            ["site_id"], ["site.id"], name=op.f("analytics_chats_site_id_fkey"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("analytics_chats_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("analytics_chats_pkey")),
    )
    op.create_index(
        op.f("analytics_chats_site_idx"),
        "analytics_chats",
        ["user_id", "site_id", "updated_at"],
        unique=False,
    )
    op.create_table(
        "analytics_chat_messages",
        sa.Column("id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("chat_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("role", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("text", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column(
            "seq",
            sa.BIGINT(),
            sa.Identity(
                always=False,
                start=1,
                increment=1,
                minvalue=1,
                maxvalue=9223372036854775807,
                cycle=False,
                cache=1,
            ),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["chat_id"],
            ["analytics_chats.id"],
            name=op.f("analytics_chat_messages_chat_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("analytics_chat_messages_pkey")),
    )
    op.create_index(
        op.f("analytics_chat_messages_chat_idx"),
        "analytics_chat_messages",
        ["chat_id", "seq"],
        unique=False,
    )
