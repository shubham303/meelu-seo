"""agent definitions declare their desks, providers and web access

Revision ID: f3b8d1e6a9c4
Revises: ccf6df7f56e8
Create Date: 2026-11-15 06:00:00

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "f3b8d1e6a9c4"
down_revision = "ccf6df7f56e8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for column in ("desks", "providers"):
        op.add_column(
            "agent_definitions",
            sa.Column(
                column,
                postgresql.ARRAY(sa.Text()),
                server_default=sa.text("'{}'::text[]"),
                nullable=False,
            ),
        )
    op.add_column(
        "agent_definitions",
        sa.Column("web", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("agent_definitions", "web")
    op.drop_column("agent_definitions", "providers")
    op.drop_column("agent_definitions", "desks")
