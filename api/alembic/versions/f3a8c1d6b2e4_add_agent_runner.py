"""add agent runner tasks, runner keys and own llm keys

Revision ID: f3a8c1d6b2e4
Revises: e7c2b4d9a1f0
Create Date: 2026-11-05 12:00:00.000000

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'f3a8c1d6b2e4'
down_revision = 'e7c2b4d9a1f0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('agent_task',
    sa.Column('site_id', sa.Text(), nullable=True),
    sa.Column('task_key', sa.Text(), nullable=True),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('empty_hint', sa.Text(), server_default=sa.text("''"), nullable=False),
    sa.Column('draft', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('params', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('suggestions', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('is_global', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('auto_start', sa.Text(), nullable=True),
    sa.Column('prompt_surface', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), server_default=sa.text("'idle'"), nullable=False),
    sa.Column('done', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('sdk_session_id', sa.Text(), nullable=True),
    sa.Column('items', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('agent_task_user_idx', 'agent_task', ['user_id', 'created_at'], unique=False)
    op.create_table('agent_runner_key',
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('api_key_id', sa.Text(), nullable=False),
    sa.Column('key_sealed', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['api_key_id'], ['api_keys.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id'),
    sa.UniqueConstraint('api_key_id')
    )
    op.create_table('llm_own_key',
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('key_sealed', sa.Text(), nullable=False),
    sa.Column('preview', sa.Text(), nullable=False),
    sa.Column('default_model', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'provider')
    )


def downgrade() -> None:
    op.drop_table('llm_own_key')
    op.drop_table('agent_runner_key')
    op.drop_index('agent_task_user_idx', table_name='agent_task')
    op.drop_table('agent_task')
