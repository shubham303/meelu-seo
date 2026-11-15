"""agent run events and step

Revision ID: 3325ee7d0009
Revises: 7ff26cd7b519
Create Date: 2026-11-15 17:29:47.115773

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "3325ee7d0009"
down_revision = "7ff26cd7b519"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "site_agent_run_events",
        sa.Column("run_id", sa.Text(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["run_id"], ["site_agent_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "seq"),
    )
    op.create_index(
        "site_agent_run_events_created_idx",
        "site_agent_run_events",
        ["created_at"],
        unique=False,
    )
    op.add_column("site_agent_runs", sa.Column("step", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("site_agent_runs", "step")
    op.drop_index("site_agent_run_events_created_idx", table_name="site_agent_run_events")
    op.drop_table("site_agent_run_events")
