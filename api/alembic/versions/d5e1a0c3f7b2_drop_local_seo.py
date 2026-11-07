"""drop local seo

Revision ID: d5e1a0c3f7b2
Revises: 7acbce3575c3
Create Date: 2026-11-05 10:00:00.000000

"""
from alembic import op

revision = 'd5e1a0c3f7b2'
down_revision = '7acbce3575c3'
branch_labels = None
depends_on = None

TABLES = (
    'local_scan_result',
    'local_scan',
    'local_search_term_monthly',
    'local_review',
    'local_profile_change',
    'local_metric_daily',
    'local_keyword',
    'local_issue',
    'local_location',
)


def upgrade() -> None:
    for table in TABLES:
        op.drop_table(table)


def downgrade() -> None:
    raise NotImplementedError('Local SEO was removed.')
