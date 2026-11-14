"""local location auto reply

Revision ID: e8a2c4f6b1d3
Revises: d4b9f3a6c2e8
Create Date: 2026-11-15 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'e8a2c4f6b1d3'
down_revision = 'd4b9f3a6c2e8'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'local_locations',
        sa.Column('auto_reply', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    )


def downgrade() -> None:
    op.drop_column('local_locations', 'auto_reply')
