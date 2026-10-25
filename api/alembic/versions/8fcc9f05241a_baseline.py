"""baseline

Revision ID: 8fcc9f05241a
Revises: 
Create Date: 2026-10-25 13:17:48.317938

"""
from alembic import op
import pgvector.sqlalchemy
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '8fcc9f05241a'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_table('provider_cache',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('cache_key', sa.Text(), nullable=False),
    sa.Column('domain', sa.Text(), nullable=False),
    sa.Column('capability', sa.Text(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('request', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('response', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('vendor_cost_micros', sa.BigInteger(), nullable=False),
    sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('cache_key')
    )
    op.create_index('provider_cache_capability_idx', 'provider_cache', ['domain', 'capability', 'fetched_at'], unique=False)
    op.create_table('social_post',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('post_key', sa.Text(), nullable=False),
    sa.Column('platform', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('external_id', sa.Text(), nullable=True),
    sa.Column('title', sa.Text(), nullable=True),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('author_handle', sa.Text(), nullable=True),
    sa.Column('author_name', sa.Text(), nullable=True),
    sa.Column('posted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('engagement', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('context', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('content_hash', sa.Text(), nullable=True),
    sa.Column('fetched_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('search', postgresql.TSVECTOR(), sa.Computed("to_tsvector('english', coalesce(title, '') || ' ' || coalesce(text, ''))", persisted=True), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=True),
    sa.Column('embed_model', sa.Text(), nullable=True),
    sa.Column('embed_attempts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('embed_error', sa.Text(), nullable=True),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('post_key')
    )
    op.create_index('social_post_pending_embed_idx', 'social_post', ['seq'], unique=False, postgresql_where=sa.text('embedding IS NULL'))
    op.create_index('social_post_platform_fetched_idx', 'social_post', ['platform', 'fetched_at'], unique=False)
    op.create_index('social_post_posted_idx', 'social_post', ['posted_at'], unique=False)
    op.create_index('social_post_search_idx', 'social_post', ['search'], unique=False, postgresql_using='gin')
    op.create_table('social_search_cursor',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('platform', sa.Text(), nullable=False),
    sa.Column('keyword', sa.Text(), nullable=False),
    sa.Column('last_fetched_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('platform', 'keyword', name='social_search_cursor_platform_keyword_key')
    )
    op.create_table('user',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('image', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('email', sa.String(length=320), nullable=False),
    sa.Column('auth_id', sa.String(length=64), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('is_superuser', sa.Boolean(), nullable=False),
    sa.Column('is_verified', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_auth_id'), 'user', ['auth_id'], unique=True)
    op.create_index(op.f('ix_user_email'), 'user', ['email'], unique=True)
    op.create_table('access_token',
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_hash')
    )
    op.create_index(op.f('ix_access_token_created_at'), 'access_token', ['created_at'], unique=False)
    op.create_table('agent_plans',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=True),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('question', sa.Text(), nullable=False),
    sa.Column('plan', sa.Text(), nullable=False),
    sa.Column('tsv', postgresql.TSVECTOR(), sa.Computed("setweight(to_tsvector('english', question), 'A') || setweight(to_tsvector('english', plan), 'B')", persisted=True), nullable=True),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('agent_plans_builtin_slug_idx', 'agent_plans', ['slug'], unique=True, postgresql_where=sa.text('user_id IS NULL'))
    op.create_index('agent_plans_tsv_idx', 'agent_plans', ['tsv'], unique=False, postgresql_using='gin')
    op.create_index('agent_plans_user_slug_idx', 'agent_plans', ['user_id', 'slug'], unique=True)
    op.create_table('api_keys',
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('key_hash', sa.Text(), nullable=False),
    sa.Column('preview', sa.Text(), nullable=False),
    sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('key_hash')
    )
    op.create_index('api_keys_user_idx', 'api_keys', ['user_id'], unique=False)
    op.create_table('credit_account',
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('balance_micros', sa.BigInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id')
    )
    op.create_table('llm_preference',
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('default_model', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id')
    )
    op.create_table('payment',
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('credit_micros', sa.BigInteger(), nullable=False),
    sa.Column('checkout_session_id', sa.Text(), nullable=True),
    sa.Column('checkout_url', sa.Text(), nullable=True),
    sa.Column('dodo_payment_id', sa.Text(), nullable=True),
    sa.Column('paid_amount', sa.Integer(), nullable=True),
    sa.Column('paid_currency', sa.Text(), nullable=True),
    sa.Column('credited_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('checkout_session_id'),
    sa.UniqueConstraint('dodo_payment_id')
    )
    op.create_index('payment_user_idx', 'payment', ['user_id', 'seq'], unique=False)
    op.create_table('post_media',
    sa.Column('data', sa.LargeBinary(), nullable=False),
    sa.Column('content_type', sa.Text(), nullable=False),
    sa.Column('byte_size', sa.Integer(), nullable=False),
    sa.Column('width', sa.Integer(), nullable=True),
    sa.Column('height', sa.Integer(), nullable=True),
    sa.Column('original_name', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('post_media_user_idx', 'post_media', ['user_id', 'created_at'], unique=False)
    op.create_table('profile',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('full_name', sa.Text(), nullable=False),
    sa.Column('role', sa.Text(), nullable=True),
    sa.Column('company', sa.Text(), nullable=True),
    sa.Column('timezone', sa.Text(), nullable=True),
    sa.Column('signature', sa.Text(), nullable=True),
    sa.Column('bio', sa.Text(), nullable=True),
    sa.Column('writing_voice', sa.Text(), nullable=True),
    sa.Column('linkedin_url', sa.Text(), nullable=True),
    sa.Column('x_url', sa.Text(), nullable=True),
    sa.Column('website_url', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('profile_user_idx', 'profile', ['user_id'], unique=True)
    op.create_table('scratchpad',
    sa.Column('tool_name', sa.Text(), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('scratchpad_updated_idx', 'scratchpad', ['updated_at'], unique=False)
    op.create_index('scratchpad_user_idx', 'scratchpad', ['user_id'], unique=False)
    op.create_table('site',
    sa.Column('domain', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'active'"), nullable=False),
    sa.Column('paused_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('markets', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('language', sa.Text(), nullable=True),
    sa.Column('repo_url', sa.Text(), nullable=True),
    sa.Column('summary', sa.Text(), nullable=True),
    sa.Column('social_links', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('sitemap_urls', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('sitemap_url_count', sa.Integer(), nullable=True),
    sa.Column('sitemap_at_root', sa.Boolean(), nullable=True),
    sa.Column('sitemaps_listing_sitemaps', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('robots_txt', sa.Text(), nullable=True),
    sa.Column('robots_status', sa.Integer(), nullable=True),
    sa.Column('robots_fetched_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('llms_txt', sa.Text(), nullable=True),
    sa.Column('llms_status', sa.Integer(), nullable=True),
    sa.Column('llms_fetched_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('crawler_access', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('host_variants', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('last_crawled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('gsc_property', sa.Text(), nullable=True),
    sa.Column('ga_property', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('site_user_domain_idx', 'site', ['user_id', 'domain'], unique=True)
    op.create_index('site_user_idx', 'site', ['user_id'], unique=False)
    op.create_table('agent_tenants',
    sa.Column('role_name', sa.Text(), nullable=False),
    sa.Column('schema_name', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('role_name'),
    sa.UniqueConstraint('schema_name'),
    sa.UniqueConstraint('user_id', 'site_id', name='agent_tenants_user_site_key')
    )
    op.create_table('analytics_chats',
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('sdk_session_id', sa.Text(), nullable=True),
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
    op.create_index('analytics_chats_site_idx', 'analytics_chats', ['user_id', 'site_id', 'updated_at'], unique=False)
    op.create_table('connected_app',
    sa.Column('user_id', sa.Text(), nullable=True),
    sa.Column('site_id', sa.Text(), nullable=True),
    sa.Column('desk', sa.Text(), nullable=False),
    sa.Column('toolkit', sa.Text(), nullable=False),
    sa.Column('account_id', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('label', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('account_id')
    )
    op.create_index('connected_app_site_idx', 'connected_app', ['site_id', 'desk', 'toolkit'], unique=False)
    op.create_table('geo_query',
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('source', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'text', name='geo_query_site_text_key')
    )
    op.create_index('geo_query_site_idx', 'geo_query', ['site_id', 'seq'], unique=False)
    op.create_table('lead_brief',
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('source', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('sources', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('plan', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'text', name='lead_brief_site_text_key')
    )
    op.create_index('lead_brief_site_idx', 'lead_brief', ['site_id', 'seq'], unique=False)
    op.create_table('lead_run',
    sa.Column('status', sa.Text(), server_default=sa.text("'running'"), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('target_count', sa.Integer(), server_default=sa.text('20'), nullable=False),
    sa.Column('round', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('found_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('shortlisted_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('kept_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('source_stats', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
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
    op.create_index('lead_run_one_running_per_user', 'lead_run', ['user_id'], unique=True, postgresql_where=sa.text("status = 'running'"))
    op.create_index('lead_run_site_idx', 'lead_run', ['site_id', 'seq'], unique=False)
    op.create_table('lead_search',
    sa.Column('platform', sa.Text(), nullable=False),
    sa.Column('query', sa.Text(), nullable=False),
    sa.Column('page', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('searched_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('results', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'platform', 'query', name='lead_search_site_query_key')
    )
    op.create_index('lead_search_searched_idx', 'lead_search', ['searched_at'], unique=False)
    op.create_table('lead_seen',
    sa.Column('identity_key', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('seen_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'identity_key', name='lead_seen_site_identity_key')
    )
    op.create_index('lead_seen_kind_seen_idx', 'lead_seen', ['kind', 'seen_at'], unique=False)
    op.create_table('llm_call',
    sa.Column('site_id', sa.Text(), nullable=True),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('purpose', sa.Text(), nullable=False),
    sa.Column('generation_id', sa.Text(), nullable=True),
    sa.Column('input_tokens', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('output_tokens', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('cache_read_tokens', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('cache_write_tokens', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('cost_micros', sa.BigInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('charged_micros', sa.BigInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('duration_ms', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('llm_call_user_idx', 'llm_call', ['user_id', 'seq'], unique=False)
    op.create_table('notes',
    sa.Column('note', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), server_default=sa.text("'note'"), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=True),
    sa.Column('embed_model', sa.Text(), nullable=True),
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
    op.create_index('notes_embedding_idx', 'notes', ['embedding'], unique=False, postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.create_index('notes_pending_idx', 'notes', ['site_id'], unique=False, postgresql_where=sa.text('embedding IS NULL'))
    op.create_index('notes_site_idx', 'notes', ['site_id'], unique=False)
    op.create_table('provider_call',
    sa.Column('site_id', sa.Text(), nullable=True),
    sa.Column('domain', sa.Text(), nullable=False),
    sa.Column('capability', sa.Text(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=True),
    sa.Column('cache_key', sa.Text(), nullable=False),
    sa.Column('cache_hit', sa.Boolean(), nullable=False),
    sa.Column('vendor_cost_micros', sa.BigInteger(), nullable=False),
    sa.Column('charged_micros', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('duration_ms', sa.Integer(), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('provider_call_user_idx', 'provider_call', ['user_id', 'seq'], unique=False)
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
    op.create_table('scratchpad_row',
    sa.Column('scratchpad_id', sa.Text(), nullable=False),
    sa.Column('row_id', sa.Integer(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('text_hash', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'pending'"), nullable=False),
    sa.Column('status_updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('attempt_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('priority', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('result', sa.Text(), nullable=True),
    sa.Column('error_reason', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['scratchpad_id'], ['scratchpad.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('scratchpad_id', 'row_id'),
    sa.UniqueConstraint('scratchpad_id', 'text_hash', name='scratchpad_row_hash_key')
    )
    op.create_index('scratchpad_row_claim_idx', 'scratchpad_row', ['scratchpad_id', 'status', sa.literal_column('priority DESC'), sa.literal_column('row_id ASC')], unique=False)
    op.create_index('scratchpad_row_status_age_idx', 'scratchpad_row', ['status', 'status_updated_at'], unique=False)
    op.create_table('seo_keyword_clusters',
    sa.Column('main_keyword', sa.Text(), nullable=False),
    sa.Column('keywords', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('core_keyword', sa.Text(), nullable=True),
    sa.Column('seeds', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('location_code', sa.Integer(), nullable=False),
    sa.Column('language_code', sa.Text(), nullable=False),
    sa.Column('volume', sa.Integer(), nullable=False),
    sa.Column('intent', sa.Text(), nullable=True),
    sa.Column('importance', sa.Text(), nullable=True),
    sa.Column('is_brand_keyword', sa.Boolean(), nullable=True),
    sa.Column('is_ranked', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'location_code', 'language_code', 'main_keyword', name='seo_keyword_clusters_key')
    )
    op.create_index('seo_keyword_clusters_importance_idx', 'seo_keyword_clusters', ['site_id', 'importance'], unique=False)
    op.create_index('seo_keyword_clusters_intent_idx', 'seo_keyword_clusters', ['site_id', 'intent'], unique=False)
    op.create_index('seo_keyword_clusters_volume_idx', 'seo_keyword_clusters', ['site_id', 'volume'], unique=False)
    op.create_table('seo_volume_history',
    sa.Column('keyword', sa.Text(), nullable=False),
    sa.Column('location_code', sa.Integer(), nullable=False),
    sa.Column('language_code', sa.Text(), nullable=False),
    sa.Column('month', sa.Date(), nullable=False),
    sa.Column('search_volume', sa.Integer(), nullable=True),
    sa.Column('clickstream_volume', sa.Integer(), nullable=True),
    sa.Column('cpc', sa.REAL(), nullable=True),
    sa.Column('competition', sa.REAL(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'keyword', 'location_code', 'language_code', 'month', name='seo_volume_history_key')
    )
    op.create_index('seo_volume_history_keyword_idx', 'seo_volume_history', ['site_id', 'keyword', 'month'], unique=False)
    op.create_table('site_audit_runs',
    sa.Column('trigger', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('rules_run', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('site_issues_found', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('page_issues_found', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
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
    op.create_index('site_audit_runs_site_idx', 'site_audit_runs', ['site_id', 'seq'], unique=False)
    op.create_table('site_backlinks',
    sa.Column('site_domain', sa.Text(), nullable=False),
    sa.Column('backlink_url', sa.Text(), nullable=False),
    sa.Column('backlinking_domain', sa.Text(), nullable=False),
    sa.Column('backlinking_url', sa.Text(), nullable=False),
    sa.Column('anchor', sa.Text(), nullable=True),
    sa.Column('item_type', sa.Text(), nullable=True),
    sa.Column('dofollow', sa.Boolean(), nullable=True),
    sa.Column('link_attributes', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('semantic_location', sa.Text(), nullable=True),
    sa.Column('links_from_domain', sa.Integer(), nullable=True),
    sa.Column('is_lost', sa.Boolean(), nullable=True),
    sa.Column('is_broken', sa.Boolean(), nullable=True),
    sa.Column('first_seen', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_seen', sa.DateTime(timezone=True), nullable=True),
    sa.Column('backlink_spam_score', sa.Integer(), nullable=True),
    sa.Column('domain_spam_score', sa.Integer(), nullable=True),
    sa.Column('domain_rank', sa.Integer(), nullable=True),
    sa.Column('page_rank', sa.Integer(), nullable=True),
    sa.Column('is_ip', sa.Boolean(), nullable=True),
    sa.Column('platform_type', sa.ARRAY(sa.Text()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('country', sa.Text(), nullable=True),
    sa.Column('page_title', sa.Text(), nullable=True),
    sa.Column('page_language', sa.Text(), nullable=True),
    sa.Column('page_status_code', sa.Integer(), nullable=True),
    sa.Column('page_external_links', sa.Integer(), nullable=True),
    sa.Column('dismissed', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'site_domain', 'backlinking_url', 'backlink_url', name='site_backlinks_key')
    )
    op.create_index('site_backlinks_linking_idx', 'site_backlinks', ['site_id', 'backlinking_domain'], unique=False)
    op.create_index('site_backlinks_target_idx', 'site_backlinks', ['site_id', 'site_domain'], unique=False)
    op.create_table('site_billing',
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('domain', sa.Text(), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=True),
    sa.Column('last_charged_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('charge_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('charged_micros', sa.BigInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'domain')
    )
    op.create_index('site_billing_due_idx', 'site_billing', ['last_charged_at'], unique=False)
    op.create_index('site_billing_site_idx', 'site_billing', ['site_id'], unique=False)
    op.create_table('site_competitors',
    sa.Column('domain', sa.Text(), nullable=False),
    sa.Column('domain_rank', sa.Integer(), nullable=True),
    sa.Column('backlinks_fetched_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'domain', name='site_competitors_key')
    )
    op.create_index('site_competitors_site_idx', 'site_competitors', ['site_id', 'created_at'], unique=False)
    op.create_table('site_crawl_jobs',
    sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
    sa.Column('trigger', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('sitemap_urls', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('frontier', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('discovered', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('fetched', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('queued', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('new_pages', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('changed', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('unchanged', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('failed', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('pages_stored', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('passages_stored', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('complete', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('stop_reason', sa.Text(), nullable=True),
    sa.Column('notes', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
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
    op.create_index('site_crawl_jobs_active_idx', 'site_crawl_jobs', ['site_id'], unique=True, postgresql_where=sa.text("status in ('queued', 'running', 'cancelling')"))
    op.create_index('site_crawl_jobs_site_idx', 'site_crawl_jobs', ['site_id', 'seq'], unique=False)
    op.create_index('site_crawl_jobs_status_idx', 'site_crawl_jobs', ['status', 'heartbeat_at'], unique=False)
    op.create_table('site_pages',
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('status', sa.Integer(), nullable=True),
    sa.Column('content_hash', sa.Text(), nullable=True),
    sa.Column('etag', sa.Text(), nullable=True),
    sa.Column('last_modified', sa.Text(), nullable=True),
    sa.Column('last_crawled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('inlinks', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('title', sa.Text(), nullable=True),
    sa.Column('title_pixels', sa.Integer(), nullable=True),
    sa.Column('meta_description', sa.Text(), nullable=True),
    sa.Column('h1', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('headings', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('body_text', sa.Text(), nullable=True),
    sa.Column('canonical', sa.Text(), nullable=True),
    sa.Column('robots_directives', sa.Text(), nullable=True),
    sa.Column('x_robots_tag', sa.Text(), nullable=True),
    sa.Column('blocked_by_robots', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('viewport_meta', sa.Text(), nullable=True),
    sa.Column('nosnippet_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('has_google_analytics', sa.Boolean(), nullable=True),
    sa.Column('social_meta_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('social_meta', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('author', sa.Text(), nullable=True),
    sa.Column('schema_types', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('schema_nodes', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('lang', sa.Text(), nullable=True),
    sa.Column('hreflang', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('format', sa.Text(), nullable=True),
    sa.Column('in_sitemap', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('depth', sa.Integer(), nullable=True),
    sa.Column('redirect_to', sa.Text(), nullable=True),
    sa.Column('redirect_final', sa.Text(), nullable=True),
    sa.Column('redirect_hops', sa.Integer(), nullable=True),
    sa.Column('fetch_error', sa.Text(), nullable=True),
    sa.Column('content_type', sa.Text(), nullable=True),
    sa.Column('images', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('external_links', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('modified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('content_changed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('word_count', sa.Integer(), nullable=True),
    sa.Column('mixed_content', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('link_score', sa.REAL(), nullable=True),
    sa.Column('chunked_from_hash', sa.Text(), nullable=True),
    sa.Column('embed_state', sa.Text(), nullable=True),
    sa.Column('embed_error', sa.Text(), nullable=True),
    sa.Column('shallow', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('shallow_reason', sa.Text(), nullable=True),
    sa.Column('visited', sa.Boolean(), server_default=sa.text('true'), nullable=False),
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
    op.create_index('site_pages_depth_idx', 'site_pages', ['site_id', 'depth'], unique=False)
    op.create_index('site_pages_freshness_idx', 'site_pages', ['site_id', 'last_crawled_at'], unique=False)
    op.create_index('site_pages_site_blocked_idx', 'site_pages', ['site_id', 'blocked_by_robots'], unique=False)
    op.create_index('site_pages_site_content_changed_idx', 'site_pages', ['site_id', 'content_changed_at'], unique=False)
    op.create_index('site_pages_site_inlinks_idx', 'site_pages', ['site_id', 'inlinks'], unique=False)
    op.create_index('site_pages_site_url_idx', 'site_pages', ['site_id', 'url'], unique=True)
    op.create_index('site_pages_site_words_idx', 'site_pages', ['site_id', 'word_count'], unique=False)
    op.create_index('site_pages_sitemap_idx', 'site_pages', ['site_id', 'in_sitemap'], unique=False)
    op.create_index('site_pages_stage_idx', 'site_pages', ['site_id', 'status', 'shallow'], unique=False)
    op.create_index('site_pages_url_trgm_idx', 'site_pages', ['url'], unique=False, postgresql_using='gin', postgresql_ops={'url': 'gin_trgm_ops'})
    op.create_table('site_render_jobs',
    sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
    sa.Column('trigger', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('scope', sa.Text(), server_default=sa.text("'sample'"), nullable=False),
    sa.Column('page_limit', sa.Integer(), nullable=True),
    sa.Column('page_url', sa.Text(), nullable=True),
    sa.Column('device', sa.Text(), server_default=sa.text("'desktop'"), nullable=False),
    sa.Column('user_agent_profile', sa.Text(), server_default=sa.text("'googlebot'"), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('total', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('rendered', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('failed', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('stop_reason', sa.Text(), nullable=True),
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
    op.create_index('site_render_jobs_active_idx', 'site_render_jobs', ['site_id'], unique=True, postgresql_where=sa.text("status in ('queued', 'running', 'cancelling')"))
    op.create_index('site_render_jobs_site_idx', 'site_render_jobs', ['site_id', 'seq'], unique=False)
    op.create_table('site_search_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('query', sa.Text(), nullable=False),
    sa.Column('page', sa.Text(), nullable=False),
    sa.Column('device', sa.Text(), nullable=False),
    sa.Column('country', sa.Text(), nullable=False),
    sa.Column('clicks', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('impressions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('position', sa.REAL(), nullable=False),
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
    op.create_index('site_search_daily_day_idx', 'site_search_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_search_daily_key_idx', 'site_search_daily', ['site_id', 'day', 'query', 'page', 'device', 'country'], unique=True)
    op.create_index('site_search_daily_page_idx', 'site_search_daily', ['site_id', 'page', 'day'], unique=False)
    op.create_index('site_search_daily_query_idx', 'site_search_daily', ['site_id', 'query', 'day'], unique=False)
    op.create_table('site_search_page_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('page', sa.Text(), nullable=False),
    sa.Column('clicks', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('impressions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('position', sa.REAL(), nullable=False),
    sa.Column('final', sa.Boolean(), server_default=sa.text('true'), nullable=False),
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
    op.create_index('site_search_page_daily_key_idx', 'site_search_page_daily', ['site_id', 'day', 'page'], unique=True)
    op.create_index('site_search_page_daily_page_idx', 'site_search_page_daily', ['site_id', 'page', 'day'], unique=False)
    op.create_table('site_search_syncs',
    sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
    sa.Column('trigger', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('property', sa.Text(), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('days_total', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('days_done', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('rows_stored', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('pages_inspected', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('first_day', sa.Date(), nullable=True),
    sa.Column('last_day', sa.Date(), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('notes', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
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
    op.create_index('site_search_syncs_active_idx', 'site_search_syncs', ['site_id'], unique=True, postgresql_where=sa.text("status in ('queued', 'running')"))
    op.create_index('site_search_syncs_site_idx', 'site_search_syncs', ['site_id', 'seq'], unique=False)
    op.create_table('site_search_totals_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('device', sa.Text(), nullable=False),
    sa.Column('clicks', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('impressions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('position', sa.REAL(), nullable=False),
    sa.Column('final', sa.Boolean(), server_default=sa.text('true'), nullable=False),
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
    op.create_index('site_search_totals_daily_key_idx', 'site_search_totals_daily', ['site_id', 'day', 'device'], unique=True)
    op.create_table('site_traffic_channels_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('channel', sa.Text(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('medium', sa.Text(), nullable=False),
    sa.Column('sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('new_users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('engaged_sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('key_events', sa.REAL(), server_default=sa.text('0'), nullable=False),
    sa.Column('revenue', sa.REAL(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_channels_daily_channel_idx', 'site_traffic_channels_daily', ['site_id', 'channel', 'day'], unique=False)
    op.create_index('site_traffic_channels_daily_day_idx', 'site_traffic_channels_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_traffic_channels_daily_key_idx', 'site_traffic_channels_daily', ['site_id', 'day', 'channel', 'source', 'medium'], unique=True)
    op.create_table('site_traffic_events_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('event_name', sa.Text(), nullable=False),
    sa.Column('event_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('key_events', sa.REAL(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_events_daily_day_idx', 'site_traffic_events_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_traffic_events_daily_key_idx', 'site_traffic_events_daily', ['site_id', 'day', 'event_name'], unique=True)
    op.create_table('site_traffic_geo_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('country', sa.Text(), nullable=False),
    sa.Column('sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('new_users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('key_events', sa.REAL(), server_default=sa.text('0'), nullable=False),
    sa.Column('revenue', sa.REAL(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_geo_daily_day_idx', 'site_traffic_geo_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_traffic_geo_daily_key_idx', 'site_traffic_geo_daily', ['site_id', 'day', 'country'], unique=True)
    op.create_table('site_traffic_landing_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('landing_page', sa.Text(), nullable=False),
    sa.Column('channel', sa.Text(), nullable=False),
    sa.Column('sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('engaged_sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('key_events', sa.REAL(), server_default=sa.text('0'), nullable=False),
    sa.Column('revenue', sa.REAL(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_landing_daily_day_idx', 'site_traffic_landing_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_traffic_landing_daily_key_idx', 'site_traffic_landing_daily', ['site_id', 'day', 'landing_page', 'channel'], unique=True)
    op.create_index('site_traffic_landing_daily_page_idx', 'site_traffic_landing_daily', ['site_id', 'landing_page', 'day'], unique=False)
    op.create_table('site_traffic_pages_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('page_path', sa.Text(), nullable=False),
    sa.Column('views', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('engagement_seconds', sa.REAL(), server_default=sa.text('0'), nullable=False),
    sa.Column('key_events', sa.REAL(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_pages_daily_day_idx', 'site_traffic_pages_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_traffic_pages_daily_key_idx', 'site_traffic_pages_daily', ['site_id', 'day', 'page_path'], unique=True)
    op.create_index('site_traffic_pages_daily_page_idx', 'site_traffic_pages_daily', ['site_id', 'page_path', 'day'], unique=False)
    op.create_table('site_traffic_syncs',
    sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
    sa.Column('trigger', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('property', sa.Text(), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('days_total', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('days_done', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('rows_stored', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('first_day', sa.Date(), nullable=True),
    sa.Column('last_day', sa.Date(), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('notes', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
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
    op.create_index('site_traffic_syncs_active_idx', 'site_traffic_syncs', ['site_id'], unique=True, postgresql_where=sa.text("status in ('queued', 'running')"))
    op.create_index('site_traffic_syncs_site_idx', 'site_traffic_syncs', ['site_id', 'seq'], unique=False)
    op.create_table('site_traffic_tech_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('device_category', sa.Text(), nullable=False),
    sa.Column('os', sa.Text(), nullable=False),
    sa.Column('browser', sa.Text(), nullable=False),
    sa.Column('sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('users', sa.Integer(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_tech_daily_day_idx', 'site_traffic_tech_daily', ['site_id', 'day'], unique=False)
    op.create_index('site_traffic_tech_daily_key_idx', 'site_traffic_tech_daily', ['site_id', 'day', 'device_category', 'os', 'browser'], unique=True)
    op.create_table('site_traffic_totals_daily',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('new_users', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('engaged_sessions', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('page_views', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('engagement_seconds', sa.REAL(), server_default=sa.text('0'), nullable=False),
    sa.Column('key_events', sa.REAL(), server_default=sa.text('0'), nullable=False),
    sa.Column('revenue', sa.REAL(), server_default=sa.text('0'), nullable=False),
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
    op.create_index('site_traffic_totals_daily_key_idx', 'site_traffic_totals_daily', ['site_id', 'day'], unique=True)
    op.create_table('social_listening_config',
    sa.Column('platforms', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', name='social_listening_config_site_key')
    )
    op.create_table('social_listening_cursor',
    sa.Column('platform', sa.Text(), nullable=False),
    sa.Column('keyword', sa.Text(), nullable=False),
    sa.Column('last_fetched_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'platform', 'keyword', name='social_listening_cursor_site_keyword_key')
    )
    op.create_table('social_listening_query',
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('source', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('keywords', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=True),
    sa.Column('embed_model', sa.Text(), nullable=True),
    sa.Column('embed_attempts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('embed_error', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'text', name='social_listening_query_site_text_key')
    )
    op.create_index('social_listening_query_site_idx', 'social_listening_query', ['site_id', 'seq'], unique=False)
    op.create_table('social_listening_run',
    sa.Column('status', sa.Text(), server_default=sa.text("'running'"), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('fetched_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('matched_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('kept_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('platform_stats', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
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
    op.create_index('social_listening_run_one_running_per_user', 'social_listening_run', ['user_id'], unique=True, postgresql_where=sa.text("status = 'running'"))
    op.create_index('social_listening_run_site_idx', 'social_listening_run', ['site_id', 'seq'], unique=False)
    op.create_table('structure_jobs',
    sa.Column('prompt', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'RUNNING'"), nullable=False),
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
    op.create_index('structure_jobs_site_idx', 'structure_jobs', ['site_id', 'status'], unique=False)
    op.create_table('user_prompts',
    sa.Column('surface', sa.Text(), nullable=False),
    sa.Column('label', sa.Text(), nullable=False),
    sa.Column('prompt', sa.Text(), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'surface', 'label', name='user_prompts_label_key')
    )
    op.create_index('user_prompts_site_surface_idx', 'user_prompts', ['site_id', 'surface'], unique=False)
    op.create_table('agent_workspace_tables',
    sa.Column('role_name', sa.Text(), nullable=False),
    sa.Column('table_name', sa.Text(), nullable=False),
    sa.Column('activity', sa.BigInteger(), nullable=False),
    sa.Column('first_seen_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_used_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['role_name'], ['agent_tenants.role_name'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('role_name', 'table_name')
    )
    op.create_table('analytics_chat_messages',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('chat_id', sa.Text(), nullable=False),
    sa.Column('role', sa.Text(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['chat_id'], ['analytics_chats.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('analytics_chat_messages_chat_idx', 'analytics_chat_messages', ['chat_id', 'seq'], unique=False)
    op.create_table('content_pieces',
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('h1', sa.Text(), server_default=sa.text("''"), nullable=False),
    sa.Column('meta_description', sa.Text(), server_default=sa.text("''"), nullable=False),
    sa.Column('slug', sa.Text(), nullable=True),
    sa.Column('target_keyword', sa.Text(), nullable=True),
    sa.Column('body_markdown', sa.Text(), server_default=sa.text("''"), nullable=False),
    sa.Column('word_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('checks', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('created_by', sa.Text(), server_default=sa.text("'user'"), nullable=False),
    sa.Column('media_source', sa.Text(), server_default=sa.text("'none'"), nullable=False),
    sa.Column('media_url', sa.Text(), nullable=True),
    sa.Column('media_alt', sa.Text(), nullable=True),
    sa.Column('media_width', sa.Integer(), nullable=True),
    sa.Column('media_height', sa.Integer(), nullable=True),
    sa.Column('media_credit_name', sa.Text(), nullable=True),
    sa.Column('media_credit_url', sa.Text(), nullable=True),
    sa.Column('media_upload_id', sa.Text(), nullable=True),
    sa.Column('source_page_id', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['media_upload_id'], ['post_media.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['source_page_id'], ['site_pages.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('content_pieces_site_updated_idx', 'content_pieces', ['site_id', 'updated_at'], unique=False)
    op.create_index('content_pieces_user_idx', 'content_pieces', ['user_id', 'created_at'], unique=False)
    op.create_table('credit_ledger',
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('delta_micros', sa.BigInteger(), nullable=False),
    sa.Column('balance_after_micros', sa.BigInteger(), nullable=False),
    sa.Column('provider_call_id', sa.Text(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['provider_call_id'], ['provider_call.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('credit_ledger_user_idx', 'credit_ledger', ['user_id', 'seq'], unique=False)
    op.create_table('geo_check',
    sa.Column('query_id', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'running'"), nullable=False),
    sa.Column('progress', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('intent', sa.Text(), nullable=True),
    sa.Column('required_points', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('verdict', sa.Text(), nullable=True),
    sa.Column('page_id', sa.Text(), nullable=True),
    sa.Column('page_url', sa.Text(), nullable=True),
    sa.Column('position', sa.REAL(), nullable=True),
    sa.Column('pages', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('ai_answers', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('page_adds', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('suggestion', sa.Text(), nullable=True),
    sa.Column('model', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['query_id'], ['geo_query.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('geo_check_one_running_per_query', 'geo_check', ['query_id'], unique=True, postgresql_where=sa.text("status = 'running'"))
    op.create_index('geo_check_query_idx', 'geo_check', ['query_id', 'seq'], unique=False)
    op.create_index('geo_check_site_idx', 'geo_check', ['site_id', 'seq'], unique=False)
    op.create_table('lead',
    sa.Column('brief_id', sa.Text(), nullable=True),
    sa.Column('run_id', sa.Text(), nullable=True),
    sa.Column('identity_key', sa.Text(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('platform', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=True),
    sa.Column('handle', sa.Text(), nullable=True),
    sa.Column('headline', sa.Text(), nullable=True),
    sa.Column('profile_url', sa.Text(), nullable=True),
    sa.Column('email', sa.Text(), nullable=True),
    sa.Column('email_source_url', sa.Text(), nullable=True),
    sa.Column('website', sa.Text(), nullable=True),
    sa.Column('snippet', sa.Text(), nullable=True),
    sa.Column('evidence', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('activity', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('enriched_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('angle', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), server_default=sa.text("'candidate'"), nullable=False),
    sa.Column('contacted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('discarded_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['brief_id'], ['lead_brief.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['run_id'], ['lead_run.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'identity_key', name='lead_site_identity_key')
    )
    op.create_index('lead_run_idx', 'lead', ['run_id'], unique=False)
    op.create_index('lead_site_status_idx', 'lead', ['site_id', 'status'], unique=False)
    op.create_table('pillar_page_suggestions',
    sa.Column('job_id', sa.Text(), nullable=False),
    sa.Column('action', sa.Text(), server_default=sa.text("'create'"), nullable=False),
    sa.Column('topic', sa.Text(), nullable=False),
    sa.Column('member_page_ids', postgresql.ARRAY(sa.String()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('member_key', sa.Text(), nullable=False),
    sa.Column('covering_page_id', sa.Text(), nullable=True),
    sa.Column('state', sa.Text(), server_default=sa.text("'draft'"), nullable=False),
    sa.Column('suggestion', sa.Text(), nullable=False),
    sa.Column('search_score', sa.REAL(), nullable=True),
    sa.Column('confidence', sa.REAL(), nullable=True),
    sa.Column('score', sa.REAL(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['covering_page_id'], ['site_pages.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['job_id'], ['structure_jobs.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'member_key', name='pillar_page_suggestions_members_idx')
    )
    op.create_index('pillar_page_suggestions_job_idx', 'pillar_page_suggestions', ['job_id'], unique=False)
    op.create_index('pillar_page_suggestions_state_idx', 'pillar_page_suggestions', ['site_id', 'state'], unique=False)
    op.create_table('site_chunks',
    sa.Column('page_id', sa.Text(), nullable=False),
    sa.Column('ordinal', sa.Integer(), nullable=False),
    sa.Column('heading_path', sa.Text(), nullable=True),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=True),
    sa.Column('embed_model', sa.Text(), nullable=True),
    sa.Column('embed_attempts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('embed_error', sa.Text(), nullable=True),
    sa.Column('from_hash', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('site_chunks_embedding_idx', 'site_chunks', ['embedding'], unique=False, postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.create_index('site_chunks_page_ordinal_idx', 'site_chunks', ['page_id', 'ordinal'], unique=True)
    op.create_index('site_chunks_pending_idx', 'site_chunks', ['site_id'], unique=False, postgresql_where=sa.text('embedding IS NULL'))
    op.create_index('site_chunks_site_idx', 'site_chunks', ['site_id'], unique=False)
    op.create_index('site_chunks_text_trgm_idx', 'site_chunks', ['text'], unique=False, postgresql_using='gin', postgresql_ops={'text': 'gin_trgm_ops'})
    op.create_index('site_chunks_tsv_idx', 'site_chunks', [sa.literal_column("to_tsvector('simple', coalesce(heading_path, '') || ' ' || text)")], unique=False, postgresql_using='gin')
    op.create_table('site_issues',
    sa.Column('run_id', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('issue', sa.Text(), nullable=False),
    sa.Column('severity', sa.Text(), server_default=sa.text("'p2'"), nullable=False),
    sa.Column('state', sa.Text(), server_default=sa.text("'open'"), nullable=False),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('issue_type', sa.Text(), server_default=sa.text("'static'"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['run_id'], ['site_audit_runs.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('run_id', 'kind', name='site_issues_kind_idx')
    )
    op.create_index('site_issues_run_state_idx', 'site_issues', ['run_id', 'state'], unique=False)
    op.create_table('site_page_index_status',
    sa.Column('page_id', sa.Text(), nullable=False),
    sa.Column('index_state', sa.Text(), nullable=True),
    sa.Column('coverage_state', sa.Text(), nullable=True),
    sa.Column('google_canonical', sa.Text(), nullable=True),
    sa.Column('last_crawl_time', sa.DateTime(timezone=True), nullable=True),
    sa.Column('index_checked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('site_page_index_status_page_idx', 'site_page_index_status', ['page_id'], unique=True)
    op.create_index('site_page_index_status_state_idx', 'site_page_index_status', ['site_id', 'index_state'], unique=False)
    op.create_table('site_page_issues',
    sa.Column('run_id', sa.Text(), nullable=False),
    sa.Column('page_id', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('issue', sa.Text(), nullable=False),
    sa.Column('severity', sa.Text(), server_default=sa.text("'p2'"), nullable=False),
    sa.Column('matched_pages', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('state', sa.Text(), server_default=sa.text("'open'"), nullable=False),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('issue_type', sa.Text(), server_default=sa.text("'static'"), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['run_id'], ['site_audit_runs.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('run_id', 'page_id', 'kind', name='site_page_issues_kind_idx')
    )
    op.create_index('site_page_issues_run_kind_idx', 'site_page_issues', ['run_id', 'kind'], unique=False)
    op.create_index('site_page_issues_run_state_idx', 'site_page_issues', ['run_id', 'state'], unique=False)
    op.create_table('site_page_links',
    sa.Column('src_page_id', sa.Text(), nullable=False),
    sa.Column('dst_page_id', sa.Text(), nullable=False),
    sa.Column('dst_url', sa.Text(), nullable=False),
    sa.Column('region', sa.Text(), server_default=sa.text("'body'"), nullable=False),
    sa.Column('rel', sa.Text(), nullable=True),
    sa.Column('anchor', sa.Text(), nullable=True),
    sa.Column('count', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('followable', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('dst_canonical', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['dst_page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['src_page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('site_page_links_dst_idx', 'site_page_links', ['site_id', 'dst_page_id'], unique=False)
    op.create_index('site_page_links_dst_url_idx', 'site_page_links', ['site_id', 'dst_url'], unique=False)
    op.create_index('site_page_links_edge_idx', 'site_page_links', ['site_id', 'src_page_id', 'dst_url', 'region'], unique=True)
    op.create_index('site_page_links_src_idx', 'site_page_links', ['site_id', 'src_page_id'], unique=False)
    op.create_table('site_page_llm_extraction',
    sa.Column('page_id', sa.Text(), nullable=False),
    sa.Column('page_type', sa.Text(), nullable=True),
    sa.Column('confidence', sa.Float(), nullable=True),
    sa.Column('broad_page_type', sa.Text(), nullable=True),
    sa.Column('broad_page_type_confidence', sa.Float(), nullable=True),
    sa.Column('extracted_from_hash', sa.Text(), nullable=True),
    sa.Column('model', sa.Text(), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('use_large_llm_review', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('extract_attempts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('extracted_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('site_page_llm_extraction_page_idx', 'site_page_llm_extraction', ['page_id'], unique=True)
    op.create_index('site_page_llm_extraction_review_idx', 'site_page_llm_extraction', ['site_id'], unique=False, postgresql_where=sa.text('use_large_llm_review'))
    op.create_index('site_page_llm_extraction_site_idx', 'site_page_llm_extraction', ['site_id'], unique=False)
    op.create_table('site_page_renders',
    sa.Column('page_id', sa.Text(), nullable=False),
    sa.Column('device', sa.Text(), server_default=sa.text("'desktop'"), nullable=False),
    sa.Column('rendered_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('render_error', sa.Text(), nullable=True),
    sa.Column('user_agent_profile', sa.Text(), server_default=sa.text("'googlebot'"), nullable=False),
    sa.Column('rendered_from_hash', sa.Text(), nullable=True),
    sa.Column('final_url', sa.Text(), nullable=True),
    sa.Column('title', sa.Text(), nullable=True),
    sa.Column('meta_description', sa.Text(), nullable=True),
    sa.Column('canonical', sa.Text(), nullable=True),
    sa.Column('h1', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('robots_directives', sa.Text(), nullable=True),
    sa.Column('word_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('internal_links', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('schema_types', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('content_hash', sa.Text(), nullable=True),
    sa.Column('console_errors', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('console_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('failed_requests', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('failed_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('blocked_assets', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('blocked_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('js_bytes', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('total_bytes', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('request_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('third_party_hosts', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('hidden_word_count', sa.Integer(), nullable=True),
    sa.Column('hidden_internal_links', sa.Integer(), nullable=True),
    sa.Column('viewport_overflow_px', sa.Integer(), nullable=True),
    sa.Column('small_tap_targets', sa.Integer(), nullable=True),
    sa.Column('status', sa.Integer(), nullable=True),
    sa.Column('document_bytes', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('html_bytes', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('settle_reason', sa.Text(), nullable=True),
    sa.Column('pending_requests', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('pending_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('main_frame_navigations', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('visible_word_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('exception_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('soft404_signal', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('service_worker', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('internal_link_urls', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('external_link_hosts', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('uncrawlable_anchors', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('uncrawlable_nav_anchors', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('uncrawlable_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('hashbang_links', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('meta_fragment', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('dangling_fragment_links', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('load_more_control', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('pagination_links', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('images', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('images_without_src', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('images_without_src_above_fold', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('shadow_dom_words', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('plugin_content', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('title_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('description_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('canonical_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('canonical_hrefs', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('robots_meta_contents', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('schema_blocks', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('schema_invalid_blocks', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('schema_hashes', postgresql.ARRAY(sa.TEXT()), server_default=sa.text("'{}'::text[]"), nullable=False),
    sa.Column('hreflang', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('hreflang_invalid', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('social_meta_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('nosnippet_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('template_tokens_head', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('template_tokens_body', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('viewport_meta', sa.Text(), nullable=True),
    sa.Column('failed_data_requests', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('failed_data_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('failed_scripts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('failed_script_samples', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('cors_errors', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('websocket_used', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('mixed_content_active', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('mixed_content_passive', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('largest_resource_bytes', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('largest_resource_url', sa.Text(), nullable=True),
    sa.Column('overlay_coverage', sa.REAL(), nullable=True),
    sa.Column('overlay_sample', sa.Text(), nullable=True),
    sa.Column('small_text_ratio', sa.REAL(), nullable=True),
    sa.Column('text_chars', sa.Integer(), nullable=True),
    sa.Column('html_path', sa.Text(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('site_page_renders_page_device_idx', 'site_page_renders', ['page_id', 'device'], unique=True)
    op.create_index('site_page_renders_site_idx', 'site_page_renders', ['site_id'], unique=False)
    op.create_table('social_listening_post',
    sa.Column('post_id', sa.Text(), nullable=False),
    sa.Column('query_id', sa.Text(), nullable=True),
    sa.Column('run_id', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), server_default=sa.text("'candidate'"), nullable=False),
    sa.Column('similarity', sa.REAL(), nullable=True),
    sa.Column('keep_reason', sa.Text(), nullable=True),
    sa.Column('suggested_angle', sa.Text(), nullable=True),
    sa.Column('reply_text', sa.Text(), nullable=True),
    sa.Column('replied_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['social_post.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['query_id'], ['social_listening_query.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['run_id'], ['social_listening_run.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'post_id', name='social_listening_post_site_post_key')
    )
    op.create_index('social_listening_post_post_idx', 'social_listening_post', ['post_id'], unique=False)
    op.create_index('social_listening_post_site_status_idx', 'social_listening_post', ['site_id', 'status'], unique=False)
    op.create_table('content_piece_issues',
    sa.Column('piece_id', sa.Text(), nullable=False),
    sa.Column('tool', sa.Text(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('detail', sa.Text(), nullable=True),
    sa.Column('anchor_text', sa.Text(), nullable=True),
    sa.Column('suggestion', sa.Text(), nullable=True),
    sa.Column('state', sa.Text(), server_default=sa.text("'open'"), nullable=False),
    sa.Column('run_id', sa.Text(), nullable=False),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['piece_id'], ['content_pieces.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('content_piece_issues_piece_idx', 'content_piece_issues', ['piece_id', 'state'], unique=False)
    op.create_table('link_suggestions',
    sa.Column('job_id', sa.Text(), nullable=False),
    sa.Column('from_page_id', sa.Text(), nullable=False),
    sa.Column('from_chunk_id', sa.Text(), nullable=True),
    sa.Column('to_page_id', sa.Text(), nullable=False),
    sa.Column('action', sa.Text(), server_default=sa.text("'create'"), nullable=False),
    sa.Column('state', sa.Text(), server_default=sa.text("'draft'"), nullable=False),
    sa.Column('suggestion', sa.Text(), nullable=False),
    sa.Column('search_score', sa.REAL(), nullable=True),
    sa.Column('confidence', sa.REAL(), nullable=True),
    sa.Column('score', sa.REAL(), nullable=True),
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('user_id', sa.Text(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('site_id', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['from_chunk_id'], ['site_chunks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['from_page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['job_id'], ['structure_jobs.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['site_id'], ['site.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['to_page_id'], ['site_pages.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('site_id', 'from_page_id', 'from_chunk_id', 'to_page_id', 'action', name='link_suggestions_edge_idx', postgresql_nulls_not_distinct=True)
    )
    op.create_index('link_suggestions_from_idx', 'link_suggestions', ['site_id', 'from_page_id'], unique=False)
    op.create_index('link_suggestions_job_idx', 'link_suggestions', ['job_id'], unique=False)
    op.create_index('link_suggestions_state_idx', 'link_suggestions', ['site_id', 'state'], unique=False)
    op.create_index('link_suggestions_to_idx', 'link_suggestions', ['site_id', 'to_page_id'], unique=False)


def downgrade() -> None:
    op.drop_index('link_suggestions_to_idx', table_name='link_suggestions')
    op.drop_index('link_suggestions_state_idx', table_name='link_suggestions')
    op.drop_index('link_suggestions_job_idx', table_name='link_suggestions')
    op.drop_index('link_suggestions_from_idx', table_name='link_suggestions')
    op.drop_table('link_suggestions')
    op.drop_index('content_piece_issues_piece_idx', table_name='content_piece_issues')
    op.drop_table('content_piece_issues')
    op.drop_index('social_listening_post_site_status_idx', table_name='social_listening_post')
    op.drop_index('social_listening_post_post_idx', table_name='social_listening_post')
    op.drop_table('social_listening_post')
    op.drop_index('site_page_renders_site_idx', table_name='site_page_renders')
    op.drop_index('site_page_renders_page_device_idx', table_name='site_page_renders')
    op.drop_table('site_page_renders')
    op.drop_index('site_page_llm_extraction_site_idx', table_name='site_page_llm_extraction')
    op.drop_index('site_page_llm_extraction_review_idx', table_name='site_page_llm_extraction', postgresql_where=sa.text('use_large_llm_review'))
    op.drop_index('site_page_llm_extraction_page_idx', table_name='site_page_llm_extraction')
    op.drop_table('site_page_llm_extraction')
    op.drop_index('site_page_links_src_idx', table_name='site_page_links')
    op.drop_index('site_page_links_edge_idx', table_name='site_page_links')
    op.drop_index('site_page_links_dst_url_idx', table_name='site_page_links')
    op.drop_index('site_page_links_dst_idx', table_name='site_page_links')
    op.drop_table('site_page_links')
    op.drop_index('site_page_issues_run_state_idx', table_name='site_page_issues')
    op.drop_index('site_page_issues_run_kind_idx', table_name='site_page_issues')
    op.drop_table('site_page_issues')
    op.drop_index('site_page_index_status_state_idx', table_name='site_page_index_status')
    op.drop_index('site_page_index_status_page_idx', table_name='site_page_index_status')
    op.drop_table('site_page_index_status')
    op.drop_index('site_issues_run_state_idx', table_name='site_issues')
    op.drop_table('site_issues')
    op.drop_index('site_chunks_tsv_idx', table_name='site_chunks', postgresql_using='gin')
    op.drop_index('site_chunks_text_trgm_idx', table_name='site_chunks', postgresql_using='gin', postgresql_ops={'text': 'gin_trgm_ops'})
    op.drop_index('site_chunks_site_idx', table_name='site_chunks')
    op.drop_index('site_chunks_pending_idx', table_name='site_chunks', postgresql_where=sa.text('embedding IS NULL'))
    op.drop_index('site_chunks_page_ordinal_idx', table_name='site_chunks')
    op.drop_index('site_chunks_embedding_idx', table_name='site_chunks', postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.drop_table('site_chunks')
    op.drop_index('pillar_page_suggestions_state_idx', table_name='pillar_page_suggestions')
    op.drop_index('pillar_page_suggestions_job_idx', table_name='pillar_page_suggestions')
    op.drop_table('pillar_page_suggestions')
    op.drop_index('lead_site_status_idx', table_name='lead')
    op.drop_index('lead_run_idx', table_name='lead')
    op.drop_table('lead')
    op.drop_index('geo_check_site_idx', table_name='geo_check')
    op.drop_index('geo_check_query_idx', table_name='geo_check')
    op.drop_index('geo_check_one_running_per_query', table_name='geo_check', postgresql_where=sa.text("status = 'running'"))
    op.drop_table('geo_check')
    op.drop_index('credit_ledger_user_idx', table_name='credit_ledger')
    op.drop_table('credit_ledger')
    op.drop_index('content_pieces_user_idx', table_name='content_pieces')
    op.drop_index('content_pieces_site_updated_idx', table_name='content_pieces')
    op.drop_table('content_pieces')
    op.drop_index('analytics_chat_messages_chat_idx', table_name='analytics_chat_messages')
    op.drop_table('analytics_chat_messages')
    op.drop_table('agent_workspace_tables')
    op.drop_index('user_prompts_site_surface_idx', table_name='user_prompts')
    op.drop_table('user_prompts')
    op.drop_index('structure_jobs_site_idx', table_name='structure_jobs')
    op.drop_table('structure_jobs')
    op.drop_index('social_listening_run_site_idx', table_name='social_listening_run')
    op.drop_index('social_listening_run_one_running_per_user', table_name='social_listening_run', postgresql_where=sa.text("status = 'running'"))
    op.drop_table('social_listening_run')
    op.drop_index('social_listening_query_site_idx', table_name='social_listening_query')
    op.drop_table('social_listening_query')
    op.drop_table('social_listening_cursor')
    op.drop_table('social_listening_config')
    op.drop_index('site_traffic_totals_daily_key_idx', table_name='site_traffic_totals_daily')
    op.drop_table('site_traffic_totals_daily')
    op.drop_index('site_traffic_tech_daily_key_idx', table_name='site_traffic_tech_daily')
    op.drop_index('site_traffic_tech_daily_day_idx', table_name='site_traffic_tech_daily')
    op.drop_table('site_traffic_tech_daily')
    op.drop_index('site_traffic_syncs_site_idx', table_name='site_traffic_syncs')
    op.drop_index('site_traffic_syncs_active_idx', table_name='site_traffic_syncs', postgresql_where=sa.text("status in ('queued', 'running')"))
    op.drop_table('site_traffic_syncs')
    op.drop_index('site_traffic_pages_daily_page_idx', table_name='site_traffic_pages_daily')
    op.drop_index('site_traffic_pages_daily_key_idx', table_name='site_traffic_pages_daily')
    op.drop_index('site_traffic_pages_daily_day_idx', table_name='site_traffic_pages_daily')
    op.drop_table('site_traffic_pages_daily')
    op.drop_index('site_traffic_landing_daily_page_idx', table_name='site_traffic_landing_daily')
    op.drop_index('site_traffic_landing_daily_key_idx', table_name='site_traffic_landing_daily')
    op.drop_index('site_traffic_landing_daily_day_idx', table_name='site_traffic_landing_daily')
    op.drop_table('site_traffic_landing_daily')
    op.drop_index('site_traffic_geo_daily_key_idx', table_name='site_traffic_geo_daily')
    op.drop_index('site_traffic_geo_daily_day_idx', table_name='site_traffic_geo_daily')
    op.drop_table('site_traffic_geo_daily')
    op.drop_index('site_traffic_events_daily_key_idx', table_name='site_traffic_events_daily')
    op.drop_index('site_traffic_events_daily_day_idx', table_name='site_traffic_events_daily')
    op.drop_table('site_traffic_events_daily')
    op.drop_index('site_traffic_channels_daily_key_idx', table_name='site_traffic_channels_daily')
    op.drop_index('site_traffic_channels_daily_day_idx', table_name='site_traffic_channels_daily')
    op.drop_index('site_traffic_channels_daily_channel_idx', table_name='site_traffic_channels_daily')
    op.drop_table('site_traffic_channels_daily')
    op.drop_index('site_search_totals_daily_key_idx', table_name='site_search_totals_daily')
    op.drop_table('site_search_totals_daily')
    op.drop_index('site_search_syncs_site_idx', table_name='site_search_syncs')
    op.drop_index('site_search_syncs_active_idx', table_name='site_search_syncs', postgresql_where=sa.text("status in ('queued', 'running')"))
    op.drop_table('site_search_syncs')
    op.drop_index('site_search_page_daily_page_idx', table_name='site_search_page_daily')
    op.drop_index('site_search_page_daily_key_idx', table_name='site_search_page_daily')
    op.drop_table('site_search_page_daily')
    op.drop_index('site_search_daily_query_idx', table_name='site_search_daily')
    op.drop_index('site_search_daily_page_idx', table_name='site_search_daily')
    op.drop_index('site_search_daily_key_idx', table_name='site_search_daily')
    op.drop_index('site_search_daily_day_idx', table_name='site_search_daily')
    op.drop_table('site_search_daily')
    op.drop_index('site_render_jobs_site_idx', table_name='site_render_jobs')
    op.drop_index('site_render_jobs_active_idx', table_name='site_render_jobs', postgresql_where=sa.text("status in ('queued', 'running', 'cancelling')"))
    op.drop_table('site_render_jobs')
    op.drop_index('site_pages_url_trgm_idx', table_name='site_pages', postgresql_using='gin', postgresql_ops={'url': 'gin_trgm_ops'})
    op.drop_index('site_pages_stage_idx', table_name='site_pages')
    op.drop_index('site_pages_sitemap_idx', table_name='site_pages')
    op.drop_index('site_pages_site_words_idx', table_name='site_pages')
    op.drop_index('site_pages_site_url_idx', table_name='site_pages')
    op.drop_index('site_pages_site_inlinks_idx', table_name='site_pages')
    op.drop_index('site_pages_site_content_changed_idx', table_name='site_pages')
    op.drop_index('site_pages_site_blocked_idx', table_name='site_pages')
    op.drop_index('site_pages_freshness_idx', table_name='site_pages')
    op.drop_index('site_pages_depth_idx', table_name='site_pages')
    op.drop_table('site_pages')
    op.drop_index('site_crawl_jobs_status_idx', table_name='site_crawl_jobs')
    op.drop_index('site_crawl_jobs_site_idx', table_name='site_crawl_jobs')
    op.drop_index('site_crawl_jobs_active_idx', table_name='site_crawl_jobs', postgresql_where=sa.text("status in ('queued', 'running', 'cancelling')"))
    op.drop_table('site_crawl_jobs')
    op.drop_index('site_competitors_site_idx', table_name='site_competitors')
    op.drop_table('site_competitors')
    op.drop_index('site_billing_site_idx', table_name='site_billing')
    op.drop_index('site_billing_due_idx', table_name='site_billing')
    op.drop_table('site_billing')
    op.drop_index('site_backlinks_target_idx', table_name='site_backlinks')
    op.drop_index('site_backlinks_linking_idx', table_name='site_backlinks')
    op.drop_table('site_backlinks')
    op.drop_index('site_audit_runs_site_idx', table_name='site_audit_runs')
    op.drop_table('site_audit_runs')
    op.drop_index('seo_volume_history_keyword_idx', table_name='seo_volume_history')
    op.drop_table('seo_volume_history')
    op.drop_index('seo_keyword_clusters_volume_idx', table_name='seo_keyword_clusters')
    op.drop_index('seo_keyword_clusters_intent_idx', table_name='seo_keyword_clusters')
    op.drop_index('seo_keyword_clusters_importance_idx', table_name='seo_keyword_clusters')
    op.drop_table('seo_keyword_clusters')
    op.drop_index('scratchpad_row_status_age_idx', table_name='scratchpad_row')
    op.drop_index('scratchpad_row_claim_idx', table_name='scratchpad_row')
    op.drop_table('scratchpad_row')
    op.drop_index('reports_site_idx', table_name='reports')
    op.drop_index('reports_desk_idx', table_name='reports')
    op.drop_table('reports')
    op.drop_index('provider_call_user_idx', table_name='provider_call')
    op.drop_table('provider_call')
    op.drop_index('notes_site_idx', table_name='notes')
    op.drop_index('notes_pending_idx', table_name='notes', postgresql_where=sa.text('embedding IS NULL'))
    op.drop_index('notes_embedding_idx', table_name='notes', postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.drop_table('notes')
    op.drop_index('llm_call_user_idx', table_name='llm_call')
    op.drop_table('llm_call')
    op.drop_index('lead_seen_kind_seen_idx', table_name='lead_seen')
    op.drop_table('lead_seen')
    op.drop_index('lead_search_searched_idx', table_name='lead_search')
    op.drop_table('lead_search')
    op.drop_index('lead_run_site_idx', table_name='lead_run')
    op.drop_index('lead_run_one_running_per_user', table_name='lead_run', postgresql_where=sa.text("status = 'running'"))
    op.drop_table('lead_run')
    op.drop_index('lead_brief_site_idx', table_name='lead_brief')
    op.drop_table('lead_brief')
    op.drop_index('geo_query_site_idx', table_name='geo_query')
    op.drop_table('geo_query')
    op.drop_index('connected_app_site_idx', table_name='connected_app')
    op.drop_table('connected_app')
    op.drop_index('analytics_chats_site_idx', table_name='analytics_chats')
    op.drop_table('analytics_chats')
    op.drop_table('agent_tenants')
    op.drop_index('site_user_idx', table_name='site')
    op.drop_index('site_user_domain_idx', table_name='site')
    op.drop_table('site')
    op.drop_index('scratchpad_user_idx', table_name='scratchpad')
    op.drop_index('scratchpad_updated_idx', table_name='scratchpad')
    op.drop_table('scratchpad')
    op.drop_index('profile_user_idx', table_name='profile')
    op.drop_table('profile')
    op.drop_index('post_media_user_idx', table_name='post_media')
    op.drop_table('post_media')
    op.drop_index('payment_user_idx', table_name='payment')
    op.drop_table('payment')
    op.drop_table('llm_preference')
    op.drop_table('credit_account')
    op.drop_index('api_keys_user_idx', table_name='api_keys')
    op.drop_table('api_keys')
    op.drop_index('agent_plans_user_slug_idx', table_name='agent_plans')
    op.drop_index('agent_plans_tsv_idx', table_name='agent_plans', postgresql_using='gin')
    op.drop_index('agent_plans_builtin_slug_idx', table_name='agent_plans', postgresql_where=sa.text('user_id IS NULL'))
    op.drop_table('agent_plans')
    op.drop_index(op.f('ix_access_token_created_at'), table_name='access_token')
    op.drop_table('access_token')
    op.drop_index(op.f('ix_user_email'), table_name='user')
    op.drop_index(op.f('ix_user_auth_id'), table_name='user')
    op.drop_table('user')
    op.drop_table('social_search_cursor')
    op.drop_index('social_post_search_idx', table_name='social_post', postgresql_using='gin')
    op.drop_index('social_post_posted_idx', table_name='social_post')
    op.drop_index('social_post_platform_fetched_idx', table_name='social_post')
    op.drop_index('social_post_pending_embed_idx', table_name='social_post', postgresql_where=sa.text('embedding IS NULL'))
    op.drop_table('social_post')
    op.drop_index('provider_cache_capability_idx', table_name='provider_cache')
    op.drop_table('provider_cache')
