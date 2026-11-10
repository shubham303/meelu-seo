"""geo picked page and reused checks

Revision ID: 435f4b2b714e
Revises: 5c2e9b7d4a13
Create Date: 2026-11-10 22:35:56.403526

"""
from alembic import op
import sqlalchemy as sa


revision = '435f4b2b714e'
down_revision = '5c2e9b7d4a13'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('geo_check', sa.Column('reused_from_id', sa.Text(), nullable=True))
    op.create_foreign_key(
        'geo_check_reused_from_id_fkey', 'geo_check', 'geo_check',
        ['reused_from_id'], ['id'], ondelete='SET NULL',
    )
    op.add_column('geo_query', sa.Column('page_id', sa.Text(), nullable=True))
    op.create_foreign_key(
        'geo_query_page_id_fkey', 'geo_query', 'site_pages',
        ['page_id'], ['id'], ondelete='SET NULL',
    )


def downgrade() -> None:
    op.drop_constraint('geo_query_page_id_fkey', 'geo_query', type_='foreignkey')
    op.drop_column('geo_query', 'page_id')
    op.drop_constraint('geo_check_reused_from_id_fkey', 'geo_check', type_='foreignkey')
    op.drop_column('geo_check', 'reused_from_id')
