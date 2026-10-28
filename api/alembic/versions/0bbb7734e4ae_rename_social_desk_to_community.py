"""rename social connected-app desk to community

Revision ID: 0bbb7734e4ae
Revises: 65a63dcd0a4e
Create Date: 2026-10-26 13:19:02.185270

"""
from alembic import op

revision = '0bbb7734e4ae'
down_revision = '65a63dcd0a4e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE connected_app SET desk = 'community' WHERE desk = 'social'")


def downgrade() -> None:
    op.execute("UPDATE connected_app SET desk = 'social' WHERE desk = 'community'")
