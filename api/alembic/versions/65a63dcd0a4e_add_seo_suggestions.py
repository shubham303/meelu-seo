"""add seo_suggestions

Revision ID: 65a63dcd0a4e
Revises: 2ab5661bc87c
Create Date: 2026-10-27 12:00:00.000000

"""
import sqlalchemy as sa

from alembic import op

revision = '65a63dcd0a4e'
down_revision = '2ab5661bc87c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('seo_suggestions',
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('suggestion', sa.Text(), nullable=False),
    sa.Column('evidence', sa.Text(), nullable=False),
    sa.Column('urls', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('keyword', sa.Text(), nullable=True),
    sa.Column('priority', sa.Text(), server_default=sa.text("'p2'"), nullable=False),
    sa.Column('state', sa.Text(), server_default=sa.text("'open'"), nullable=False),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('report_id', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['report_id'], ['reports.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('seo_suggestions_report_idx', 'seo_suggestions', ['report_id'], unique=False)
    op.create_index('seo_suggestions_state_idx', 'seo_suggestions', ['site_id', 'state', 'created_at'], unique=False)


def downgrade() -> None:
    op.drop_index('seo_suggestions_state_idx', table_name='seo_suggestions')
    op.drop_index('seo_suggestions_report_idx', table_name='seo_suggestions')
    op.drop_table('seo_suggestions')
