"""drop agent plans

Revision ID: 5c2e9b7d4a13
Revises: 4899804c409d
Create Date: 2026-11-10 21:00:00.000000

"""
from alembic import op

revision = '5c2e9b7d4a13'
down_revision = '4899804c409d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("drop table if exists agent_plans")


def downgrade() -> None:
    raise NotImplementedError("Agent plans were removed; there is nothing to restore.")
