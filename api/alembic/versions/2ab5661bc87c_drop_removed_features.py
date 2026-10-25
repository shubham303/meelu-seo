"""drop social listening, find leads, scratchpad and unused columns

Revision ID: 2ab5661bc87c
Revises: 8fcc9f05241a
Create Date: 2026-10-25 21:53:39.092792

"""
from alembic import op

revision = '2ab5661bc87c'
down_revision = '8fcc9f05241a'
branch_labels = None
depends_on = None

TABLES = (
    'social_listening_post',
    'social_listening_run',
    'social_listening_query',
    'social_listening_cursor',
    'social_listening_config',
    'social_search_cursor',
    'social_post',
    'lead',
    'lead_seen',
    'lead_search',
    'lead_run',
    'lead_brief',
    'scratchpad_row',
    'scratchpad',
)

COLUMNS = (
    ('site', 'social_links'),
    ('site_crawl_jobs', 'passages_stored'),
    ('agent_workspace_tables', 'first_seen_at'),
    ('content_pieces', 'media_credit_name'),
    ('content_pieces', 'media_credit_url'),
)


def upgrade() -> None:
    for table in TABLES:
        op.execute(f'DROP TABLE IF EXISTS {table} CASCADE')
    for table, column in COLUMNS:
        op.execute(f'ALTER TABLE {table} DROP COLUMN IF EXISTS {column}')


def downgrade() -> None:
    raise NotImplementedError('These features and columns were removed.')
