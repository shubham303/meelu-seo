"""agent tenants without a website

Revision ID: 4899804c409d
Revises: d1950c0f8368
Create Date: 2026-11-07 18:48:36.157819

"""

import sqlalchemy as sa
from alembic import op

revision = "4899804c409d"
down_revision = "d1950c0f8368"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("agent_tenants", "site_id", existing_type=sa.TEXT(), nullable=True)


def downgrade() -> None:
    op.alter_column("agent_tenants", "site_id", existing_type=sa.TEXT(), nullable=False)
