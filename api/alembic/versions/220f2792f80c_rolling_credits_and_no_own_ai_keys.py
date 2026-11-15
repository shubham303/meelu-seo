"""rolling credits and no own ai keys

Revision ID: 220f2792f80c
Revises: 29580e6add27
Create Date: 2026-11-15 10:42:01

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "220f2792f80c"
down_revision = "29580e6add27"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "credit_grants",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("ref", sa.Text(), nullable=False),
        sa.Column("credits", sa.BigInteger(), nullable=False),
        sa.Column("capped_credits", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("plan", sa.Text(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("user_id", sa.Text(), nullable=False),
        sa.Column("seq", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "ref", name="credit_grants_user_ref_key"),
    )
    op.create_index("credit_grants_user_idx", "credit_grants", ["user_id", "seq"], unique=False)
    op.drop_table("llm_preference")
    op.drop_table("llm_own_key")
    op.add_column(
        "account_subscriptions",
        sa.Column(
            "plan_credits_micros", sa.BigInteger(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.add_column(
        "account_subscriptions",
        sa.Column(
            "extra_credits_micros", sa.BigInteger(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.add_column(
        "account_subscriptions",
        sa.Column(
            "settled_usage_micros", sa.BigInteger(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.drop_column("account_subscriptions", "allowance_override_micros")
    op.drop_column("llm_call", "included")
    op.drop_column("provider_call", "included")
    op.drop_column("site_agent_runs", "requested")


def downgrade() -> None:
    op.add_column(
        "site_agent_runs",
        sa.Column(
            "requested",
            sa.BOOLEAN(),
            server_default=sa.text("false"),
            autoincrement=False,
            nullable=False,
        ),
    )
    op.add_column(
        "provider_call",
        sa.Column(
            "included",
            sa.BOOLEAN(),
            server_default=sa.text("false"),
            autoincrement=False,
            nullable=False,
        ),
    )
    op.add_column(
        "llm_call",
        sa.Column(
            "included",
            sa.BOOLEAN(),
            server_default=sa.text("false"),
            autoincrement=False,
            nullable=False,
        ),
    )
    op.add_column(
        "account_subscriptions",
        sa.Column("allowance_override_micros", sa.BIGINT(), autoincrement=False, nullable=True),
    )
    op.drop_column("account_subscriptions", "settled_usage_micros")
    op.drop_column("account_subscriptions", "extra_credits_micros")
    op.drop_column("account_subscriptions", "plan_credits_micros")
    op.create_table(
        "llm_own_key",
        sa.Column("user_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("provider", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("key_sealed", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("preview", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("default_model", sa.TEXT(), autoincrement=False, nullable=False),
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
            ["user_id"], ["user.id"], name=op.f("llm_own_key_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", "provider", name=op.f("llm_own_key_pkey")),
    )
    op.create_table(
        "llm_preference",
        sa.Column("user_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("default_model", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("llm_preference_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("llm_preference_pkey")),
    )
    op.drop_index("credit_grants_user_idx", table_name="credit_grants")
    op.drop_table("credit_grants")
