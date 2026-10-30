"""backlinks desk owns its fetch times

Revision ID: c41d2e7b9a10
Revises: b0ec78eeca72
Create Date: 2026-10-30 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = "c41d2e7b9a10"
down_revision = "b0ec78eeca72"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("site_competitors", "backlinks_fetched_at")


def downgrade() -> None:
    op.add_column(
        "site_competitors",
        sa.Column("backlinks_fetched_at", sa.DateTime(timezone=True), nullable=True),
    )
