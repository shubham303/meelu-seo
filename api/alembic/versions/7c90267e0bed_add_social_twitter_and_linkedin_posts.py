"""add social twitter and linkedin posts

Revision ID: 7c90267e0bed
Revises: 435f4b2b714e
Create Date: 2026-11-12 18:07:21.294176

"""
from alembic import op
import sqlalchemy as sa


revision = '7c90267e0bed'
down_revision = '435f4b2b714e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('social_linkedin_posts',
    sa.Column('connection_id', sa.Text(), nullable=True),
    sa.Column('account_label', sa.Text(), nullable=True),
    sa.Column('author_urn', sa.Text(), nullable=False),
    sa.Column('post_urn', sa.Text(), nullable=True),
    sa.Column('visibility', sa.Text(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=True),
    sa.Column('links', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('posted_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('impressions', sa.Integer(), nullable=True),
    sa.Column('likes', sa.Integer(), nullable=True),
    sa.Column('comments', sa.Integer(), nullable=True),
    sa.Column('reposts', sa.Integer(), nullable=True),
    sa.Column('metrics_refreshed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('metrics_error', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['connection_id'], ['connected_app.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'post_urn', name='social_linkedin_posts_urn_key')
    )
    op.create_index('social_linkedin_posts_site_idx', 'social_linkedin_posts', ['site_id', 'posted_at'], unique=False)
    op.create_table('social_twitter_posts',
    sa.Column('connection_id', sa.Text(), nullable=True),
    sa.Column('account_label', sa.Text(), nullable=True),
    sa.Column('tweet_id', sa.Text(), nullable=True),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=True),
    sa.Column('links', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('posted_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('impressions', sa.Integer(), nullable=True),
    sa.Column('likes', sa.Integer(), nullable=True),
    sa.Column('comments', sa.Integer(), nullable=True),
    sa.Column('reposts', sa.Integer(), nullable=True),
    sa.Column('quotes', sa.Integer(), nullable=True),
    sa.Column('bookmarks', sa.Integer(), nullable=True),
    sa.Column('metrics_refreshed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('metrics_error', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['connection_id'], ['connected_app.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'tweet_id', name='social_twitter_posts_tweet_key')
    )
    op.create_index('social_twitter_posts_site_idx', 'social_twitter_posts', ['site_id', 'posted_at'], unique=False)


def downgrade() -> None:
    op.drop_index('social_twitter_posts_site_idx', table_name='social_twitter_posts')
    op.drop_table('social_twitter_posts')
    op.drop_index('social_linkedin_posts_site_idx', table_name='social_linkedin_posts')
    op.drop_table('social_linkedin_posts')
