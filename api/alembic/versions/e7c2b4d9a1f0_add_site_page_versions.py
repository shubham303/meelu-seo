"""add site page versions and site crawl tokens

Revision ID: e7c2b4d9a1f0
Revises: d5e1a0c3f7b2
Create Date: 2026-11-05 12:00:00.000000

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'e7c2b4d9a1f0'
down_revision = 'd5e1a0c3f7b2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'site_page_versions',
        sa.Column('page_id', sa.Text(), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('crawl_job_id', sa.Text(), nullable=True),
        sa.Column('captured_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            'changed_fields',
            postgresql.ARRAY(postgresql.TEXT()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column('status', sa.Integer(), nullable=True),
        sa.Column('content_hash', sa.Text(), nullable=True),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('meta_description', sa.Text(), nullable=True),
        sa.Column(
            'h1',
            postgresql.ARRAY(postgresql.TEXT()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column(
            'headings',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column('canonical', sa.Text(), nullable=True),
        sa.Column('robots_directives', sa.Text(), nullable=True),
        sa.Column('redirect_final', sa.Text(), nullable=True),
        sa.Column(
            'schema_types',
            postgresql.ARRAY(postgresql.TEXT()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column('word_count', sa.Integer(), nullable=True),
        sa.Column('body_text', sa.Text(), nullable=True),
        sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('id', sa.Text(), nullable=False),
        sa.Column('user_id', sa.Text(), nullable=False),
        sa.Column('site_id', sa.Text(), nullable=False),
        sa.Column(
            'created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False
        ),
        sa.Column(
            'updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False
        ),
        sa.ForeignKeyConstraint(['crawl_job_id'], ['site_crawl_jobs.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'site_page_versions_page_idx', 'site_page_versions', ['page_id', 'captured_at']
    )
    op.create_index(
        'site_page_versions_site_captured_idx', 'site_page_versions', ['site_id', 'captured_at']
    )
    op.create_index(
        'site_page_versions_changed_fields_idx',
        'site_page_versions',
        ['changed_fields'],
        postgresql_using='gin',
    )


    op.add_column(
        'site',
        sa.Column(
            'crawl_token',
            sa.Text(),
            server_default=sa.text(
                "'mlc_' || replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '')"
            ),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column('site', 'crawl_token')
    op.drop_table('site_page_versions')
