"""user subscribed_at

Revision ID: a7c2e9f4b1d8
Revises: f3b8d1e6a9c4
Create Date: 2026-11-15 12:00:00

"""

import sqlalchemy as sa

from alembic import op

revision = "a7c2e9f4b1d8"
down_revision = "f3b8d1e6a9c4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user", sa.Column("subscribed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("user", "subscribed_at")
