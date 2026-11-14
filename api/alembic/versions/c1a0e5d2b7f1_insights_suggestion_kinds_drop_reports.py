"""add analytics insights, suggestion kinds and fingerprints, drop reports

Revision ID: c1a0e5d2b7f1
Revises: 2d8eb3772f5f
Create Date: 2026-11-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'c1a0e5d2b7f1'
down_revision = '2d8eb3772f5f'
branch_labels = None
depends_on = None


def _add_kind_facts_fingerprint(table: str) -> None:
    op.add_column(table, sa.Column('kind', sa.Text(), server_default=sa.text("'other'"), nullable=False))
    op.add_column(table, sa.Column('facts', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False))
    op.add_column(table, sa.Column('fingerprint', sa.Text(), nullable=True))
    op.execute(f"UPDATE {table} SET fingerprint = md5(id)")
    op.alter_column(table, 'fingerprint', nullable=False)
    op.create_unique_constraint(f'{table}_site_fingerprint_key', table, ['site_id', 'fingerprint'])


def _drop_kind_facts_fingerprint(table: str) -> None:
    op.drop_constraint(f'{table}_site_fingerprint_key', table, type_='unique')
    op.drop_column(table, 'fingerprint')
    op.drop_column(table, 'facts')
    op.drop_column(table, 'kind')


def upgrade() -> None:
    op.create_table('analytics_insights',
    sa.Column('agent_key', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('area', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('how', sa.Text(), nullable=False),
    sa.Column('confidence', sa.Text(), nullable=False),
    sa.Column('metric', sa.Text(), nullable=False),
    sa.Column('period', sa.Text(), nullable=False),
    sa.Column('event', sa.Text(), nullable=True),
    sa.Column('event_date', sa.Date(), nullable=True),
    sa.Column('facts', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('fingerprint', sa.Text(), nullable=False),
    sa.Column('state', sa.Text(), server_default=sa.text("'new'"), nullable=False),
    sa.Column('suggestion_ref', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'fingerprint', name='analytics_insights_site_fingerprint_key')
    )
    op.create_index('analytics_insights_site_idx', 'analytics_insights', ['site_id', 'created_at'], unique=False)

    op.drop_index('seo_suggestions_report_idx', table_name='seo_suggestions')
    op.drop_column('seo_suggestions', 'report_id')
    _add_kind_facts_fingerprint('seo_suggestions')
    _add_kind_facts_fingerprint('local_suggestions')

    op.drop_index('reports_site_idx', table_name='reports')
    op.drop_index('reports_desk_idx', table_name='reports')
    op.drop_table('reports')


def downgrade() -> None:
    op.create_table('reports',
    sa.Column('desk', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('html', sa.Text(), nullable=False),
    sa.Column('created_by', sa.Text(), server_default=sa.text("'agent'"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('reports_desk_idx', 'reports', ['site_id', 'desk', 'created_at'], unique=False)
    op.create_index('reports_site_idx', 'reports', ['user_id', 'site_id', 'created_at'], unique=False)

    _drop_kind_facts_fingerprint('local_suggestions')
    _drop_kind_facts_fingerprint('seo_suggestions')
    op.add_column('seo_suggestions', sa.Column('report_id', sa.Text(), nullable=True))
    op.create_foreign_key('seo_suggestions_report_id_fkey', 'seo_suggestions', 'reports', ['report_id'], ['id'], ondelete='SET NULL')
    op.create_index('seo_suggestions_report_idx', 'seo_suggestions', ['report_id'], unique=False)

    op.drop_index('analytics_insights_site_idx', table_name='analytics_insights')
    op.drop_table('analytics_insights')
