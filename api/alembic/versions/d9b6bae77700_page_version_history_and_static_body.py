"""keep page versions after removal, version internal links and add static body text

Revision ID: d9b6bae77700
Revises: a9d4e2f17c35
Create Date: 2026-11-06 11:18:26.025453

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'd9b6bae77700'
down_revision = 'a9d4e2f17c35'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('site_pages', sa.Column('static_body_text', sa.Text(), nullable=True))
    op.add_column('site_page_versions', sa.Column('static_body_text', sa.Text(), nullable=True))
    op.add_column('site_page_versions', sa.Column('internal_link_urls', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False))
    op.alter_column('site_page_versions', 'page_id', existing_type=sa.TEXT(), nullable=True)
    op.create_index('site_page_versions_url_idx', 'site_page_versions', ['site_id', 'url', 'captured_at'], unique=False)
    op.drop_constraint('site_page_versions_page_id_fkey', 'site_page_versions', type_='foreignkey')
    op.create_foreign_key('site_page_versions_page_id_fkey', 'site_page_versions', 'site_pages', ['page_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('site_page_versions_page_id_fkey', 'site_page_versions', type_='foreignkey')
    op.execute("DELETE FROM site_page_versions WHERE page_id IS NULL")
    op.create_foreign_key('site_page_versions_page_id_fkey', 'site_page_versions', 'site_pages', ['page_id'], ['id'], ondelete='CASCADE')
    op.drop_index('site_page_versions_url_idx', table_name='site_page_versions')
    op.alter_column('site_page_versions', 'page_id', existing_type=sa.TEXT(), nullable=False)
    op.drop_column('site_page_versions', 'internal_link_urls')
    op.drop_column('site_page_versions', 'static_body_text')
    op.drop_column('site_pages', 'static_body_text')
