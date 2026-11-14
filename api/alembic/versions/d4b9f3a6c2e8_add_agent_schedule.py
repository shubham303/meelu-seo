"""add agent schedule

Revision ID: d4b9f3a6c2e8
Revises: c1a0e5d2b7f1
Create Date: 2026-11-15 00:30:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'd4b9f3a6c2e8'
down_revision = 'c1a0e5d2b7f1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('agent_definitions',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('key', sa.Text(), nullable=False),
    sa.Column('desk', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('job', sa.Text(), nullable=False),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('check', sa.Text(), nullable=False),
    sa.Column('prompt', sa.Text(), server_default=sa.text("''"), nullable=False),
    sa.Column('every_days', sa.Integer(), nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('version', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('model', sa.Text(), nullable=True),
    sa.Column('writes', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('needs', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('key')
    )
    op.create_table('site_desks',
    sa.Column('desk', sa.Text(), nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'desk', name='site_desks_site_desk_key')
    )
    op.create_table('site_agent_runs',
    sa.Column('agent_key', sa.Text(), nullable=False),
    sa.Column('definition_version', sa.Integer(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
    sa.Column('skip_reason', sa.Text(), nullable=True),
    sa.Column('summary', sa.Text(), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('tokens_in', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('tokens_out', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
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
    op.create_index('site_agent_runs_site_idx', 'site_agent_runs', ['site_id', 'seq'], unique=False)
    op.create_index('site_agent_runs_agent_idx', 'site_agent_runs', ['site_id', 'agent_key', 'seq'], unique=False)
    op.create_index('site_agent_runs_status_idx', 'site_agent_runs', ['status', 'seq'], unique=False)
    op.create_index('site_agent_runs_active_idx', 'site_agent_runs', ['site_id', 'agent_key'], unique=True, postgresql_where=sa.text("status in ('queued', 'running')"))


def downgrade() -> None:
    op.drop_index('site_agent_runs_active_idx', table_name='site_agent_runs', postgresql_where=sa.text("status in ('queued', 'running')"))
    op.drop_index('site_agent_runs_status_idx', table_name='site_agent_runs')
    op.drop_index('site_agent_runs_agent_idx', table_name='site_agent_runs')
    op.drop_index('site_agent_runs_site_idx', table_name='site_agent_runs')
    op.drop_table('site_agent_runs')
    op.drop_table('site_desks')
    op.drop_table('agent_definitions')
