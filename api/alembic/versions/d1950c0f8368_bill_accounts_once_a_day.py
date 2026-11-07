"""bill accounts once a day

Revision ID: d1950c0f8368
Revises: d9b6bae77700
Create Date: 2026-11-06 14:17:20.311599

"""
import sqlalchemy as sa
from alembic import op


revision = 'd1950c0f8368'
down_revision = 'd9b6bae77700'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('credit_account', sa.Column('next_charge_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index('credit_account_next_charge_idx', 'credit_account', ['next_charge_at'], unique=False)
    op.execute(
        "UPDATE credit_account SET next_charge_at = now() "
        "WHERE user_id IN (SELECT DISTINCT user_id FROM site)"
    )


def downgrade() -> None:
    op.drop_index('credit_account_next_charge_idx', table_name='credit_account')
    op.drop_column('credit_account', 'next_charge_at')
