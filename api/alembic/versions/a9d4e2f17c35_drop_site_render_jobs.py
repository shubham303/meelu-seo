"""drop site render jobs

Revision ID: a9d4e2f17c35
Revises: f3a8c1d6b2e4
Create Date: 2026-11-05 18:00:00.000000

"""
from alembic import op

revision = 'a9d4e2f17c35'
down_revision = 'f3a8c1d6b2e4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table('site_render_jobs')


def downgrade() -> None:
    raise NotImplementedError("Render jobs were folded into the crawl; there is nothing to restore.")
