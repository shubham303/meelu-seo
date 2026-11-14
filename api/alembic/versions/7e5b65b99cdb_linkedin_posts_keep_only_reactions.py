"""linkedin posts keep only reactions

Revision ID: 7e5b65b99cdb
Revises: 7c90267e0bed
Create Date: 2026-11-12 19:07:47.233613

"""
from alembic import op
import sqlalchemy as sa


revision = '7e5b65b99cdb'
down_revision = '7c90267e0bed'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column('social_linkedin_posts', 'comments')
    op.drop_column('social_linkedin_posts', 'impressions')
    op.drop_column('social_linkedin_posts', 'reposts')


def downgrade() -> None:
    op.add_column('social_linkedin_posts', sa.Column('reposts', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('social_linkedin_posts', sa.Column('impressions', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('social_linkedin_posts', sa.Column('comments', sa.INTEGER(), autoincrement=False, nullable=True))
