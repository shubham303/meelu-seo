"""tiered plans replace credits

Revision ID: 29580e6add27
Revises: a7c2e9f4b1d8
Create Date: 2026-11-15 10:11:56

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "29580e6add27"
down_revision = "a7c2e9f4b1d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "account_subscriptions",
        sa.Column("user_id", sa.Text(), nullable=False),
        sa.Column("plan", sa.Text(), server_default=sa.text("'free'"), nullable=False),
        sa.Column("period", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), server_default=sa.text("'none'"), nullable=False),
        sa.Column("dodo_subscription_id", sa.Text(), nullable=True),
        sa.Column("dodo_customer_id", sa.Text(), nullable=True),
        sa.Column("current_period_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "cancel_at_period_end", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("scheduled_plan", sa.Text(), nullable=True),
        sa.Column("scheduled_period", sa.Text(), nullable=True),
        sa.Column("allowance_override_micros", sa.BigInteger(), nullable=True),
        sa.Column("dodo_event_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("dodo_subscription_id"),
    )
    op.drop_index(op.f("credit_ledger_user_idx"), table_name="credit_ledger")
    op.drop_table("credit_ledger")
    op.drop_index(op.f("credit_account_next_charge_idx"), table_name="credit_account")
    op.drop_table("credit_account")
    op.drop_index(op.f("payment_user_idx"), table_name="payment")
    op.drop_table("payment")
    op.drop_index(op.f("site_billing_due_idx"), table_name="site_billing")
    op.drop_index(op.f("site_billing_site_idx"), table_name="site_billing")
    op.drop_table("site_billing")
    op.add_column(
        "llm_call",
        sa.Column("included", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.drop_column("llm_call", "charged_micros")
    op.add_column(
        "provider_call",
        sa.Column("included", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.drop_column("provider_call", "charged_micros")
    op.drop_column("site", "paused_at")
    op.drop_column("site", "status")
    op.add_column(
        "site_agent_runs",
        sa.Column("requested", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.drop_column("user", "subscribed_at")


def downgrade() -> None:
    op.add_column(
        "user",
        sa.Column(
            "subscribed_at", postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True
        ),
    )
    op.drop_column("site_agent_runs", "requested")
    op.add_column(
        "site",
        sa.Column(
            "status",
            sa.TEXT(),
            server_default=sa.text("'active'::text"),
            autoincrement=False,
            nullable=False,
        ),
    )
    op.add_column(
        "site",
        sa.Column(
            "paused_at", postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True
        ),
    )
    op.add_column(
        "provider_call",
        sa.Column(
            "charged_micros",
            sa.BIGINT(),
            server_default=sa.text("0"),
            autoincrement=False,
            nullable=False,
        ),
    )
    op.drop_column("provider_call", "included")
    op.add_column(
        "llm_call",
        sa.Column(
            "charged_micros",
            sa.BIGINT(),
            server_default=sa.text("0"),
            autoincrement=False,
            nullable=False,
        ),
    )
    op.drop_column("llm_call", "included")
    op.create_table(
        "site_billing",
        sa.Column("user_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("domain", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("site_id", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column(
            "last_charged_at",
            postgresql.TIMESTAMP(timezone=True),
            autoincrement=False,
            nullable=True,
        ),
        sa.Column(
            "charge_count",
            sa.INTEGER(),
            server_default=sa.text("0"),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column(
            "charged_micros",
            sa.BIGINT(),
            server_default=sa.text("0"),
            autoincrement=False,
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
            ["site_id"], ["site.id"], name=op.f("site_billing_site_id_fkey"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("site_billing_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", "domain", name=op.f("site_billing_pkey")),
    )
    op.create_index(op.f("site_billing_site_idx"), "site_billing", ["site_id"], unique=False)
    op.create_index(op.f("site_billing_due_idx"), "site_billing", ["last_charged_at"], unique=False)
    op.create_table(
        "payment",
        sa.Column("status", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("credit_micros", sa.BIGINT(), autoincrement=False, nullable=False),
        sa.Column("checkout_session_id", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column("checkout_url", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column("dodo_payment_id", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column("paid_amount", sa.INTEGER(), autoincrement=False, nullable=True),
        sa.Column("paid_currency", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column(
            "credited_at", postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True
        ),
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
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("payment_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("payment_pkey")),
        sa.UniqueConstraint(
            "checkout_session_id",
            name=op.f("payment_checkout_session_id_key"),
            postgresql_include=[],
            postgresql_nulls_not_distinct=False,
        ),
        sa.UniqueConstraint(
            "dodo_payment_id",
            name=op.f("payment_dodo_payment_id_key"),
            postgresql_include=[],
            postgresql_nulls_not_distinct=False,
        ),
    )
    op.create_index(op.f("payment_user_idx"), "payment", ["user_id", "seq"], unique=False)
    op.create_table(
        "credit_account",
        sa.Column("user_id", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column(
            "balance_micros",
            sa.BIGINT(),
            server_default=sa.text("0"),
            autoincrement=False,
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
        sa.Column(
            "next_charge_at",
            postgresql.TIMESTAMP(timezone=True),
            autoincrement=False,
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("credit_account_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("credit_account_pkey")),
    )
    op.create_index(
        op.f("credit_account_next_charge_idx"), "credit_account", ["next_charge_at"], unique=False
    )
    op.create_table(
        "credit_ledger",
        sa.Column("kind", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column("delta_micros", sa.BIGINT(), autoincrement=False, nullable=False),
        sa.Column("balance_after_micros", sa.BIGINT(), autoincrement=False, nullable=False),
        sa.Column("provider_call_id", sa.TEXT(), autoincrement=False, nullable=True),
        sa.Column("note", sa.TEXT(), autoincrement=False, nullable=True),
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
        sa.ForeignKeyConstraint(
            ["provider_call_id"],
            ["provider_call.id"],
            name=op.f("credit_ledger_provider_call_id_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("credit_ledger_user_id_fkey"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("credit_ledger_pkey")),
    )
    op.create_index(
        op.f("credit_ledger_user_idx"), "credit_ledger", ["user_id", "seq"], unique=False
    )
    op.drop_table("account_subscriptions")
