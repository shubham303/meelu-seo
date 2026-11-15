"""credit grant period start

Revision ID: 7ff26cd7b519
Revises: 220f2792f80c
Create Date: 2026-11-15 11:00:47.675210

"""

import sqlalchemy as sa

from alembic import op

revision = "7ff26cd7b519"
down_revision = "220f2792f80c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "credit_grants", sa.Column("period_start", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("credit_grants", "period_start")
