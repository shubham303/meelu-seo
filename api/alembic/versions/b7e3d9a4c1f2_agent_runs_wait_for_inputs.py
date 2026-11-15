"""agent runs wait for their inputs in one open row per site and agent

Revision ID: b7e3d9a4c1f2
Revises: 97950106b1ee
Create Date: 2026-11-15 21:00:00.000000

"""

import sqlalchemy as sa

from alembic import op

revision = "b7e3d9a4c1f2"
down_revision = "97950106b1ee"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index(
        "site_agent_runs_active_idx",
        table_name="site_agent_runs",
        postgresql_where=sa.text("status in ('queued', 'running')"),
    )
    op.create_index(
        "site_agent_runs_open_idx",
        "site_agent_runs",
        ["site_id", "agent_key"],
        unique=True,
        postgresql_where=sa.text("status in ('queued', 'running', 'waiting')"),
    )


def downgrade() -> None:
    op.drop_index(
        "site_agent_runs_open_idx",
        table_name="site_agent_runs",
        postgresql_where=sa.text("status in ('queued', 'running', 'waiting')"),
    )
    op.create_index(
        "site_agent_runs_active_idx",
        "site_agent_runs",
        ["site_id", "agent_key"],
        unique=True,
        postgresql_where=sa.text("status in ('queued', 'running')"),
    )
