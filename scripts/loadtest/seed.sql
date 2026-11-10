\set ON_ERROR_STOP on
begin;

create temp table lt as
select i,
       'user_lt' || lpad(i::text, 6, '0') as user_id,
       'site_lt' || lpad(i::text, 6, '0') as site_id,
       'lt-' || lpad(i::text, 3, '0') || '.loadtest.invalid' as domain,
       'meelu_' || encode(sha256(convert_to('loadtest-' || i || '-' || :'salt', 'UTF8')), 'hex') as raw_key
from generate_series(:first, :n) as i;

insert into "user" (id, name, email, is_active, is_superuser, is_verified)
select user_id, 'Load test ' || i, 'loadtest-' || lpad(i::text, 3, '0') || '@loadtest.invalid', true, false, true
from lt;

insert into api_keys (id, user_id, name, key_hash, preview)
select 'key_lt' || lpad(i::text, 6, '0'), user_id, 'loadtest',
       encode(sha256(convert_to(raw_key, 'UTF8')), 'hex'),
       left(raw_key, 9) || '…' || right(raw_key, 4)
from lt;

insert into credit_account (user_id, balance_micros, next_charge_at)
select user_id, 100000000, now() + interval '7 days' from lt;

insert into credit_ledger (id, user_id, kind, delta_micros, balance_after_micros, note)
select 'cl_lt' || lpad(i::text, 6, '0'), user_id, 'grant', 100000000, 100000000, 'loadtest seed' from lt;

insert into profile (id, user_id, full_name)
select 'prof_lt' || lpad(i::text, 6, '0'), user_id, 'Load test ' || i from lt;

insert into site (id, user_id, domain, name, status, summary, last_crawled_at, markets, language)
select site_id, user_id, domain, 'Load test site ' || i, 'active',
       'A synthetic website used for load testing. It sells SEO tools and writes guides about search.',
       now(), '{US}', 'en'
from lt;

insert into site_pages (
  id, user_id, site_id, url, status, content_hash, chunked_from_hash, embed_state, last_crawled_at,
  inlinks, title, meta_description, h1, body_text, static_body_text, canonical, in_sitemap, depth,
  content_type, word_count, lang, visited
)
select 'page_lt' || lpad(lt.i::text, 3, '0') || lpad(p::text, 4, '0'), lt.user_id, lt.site_id,
       'https://' || lt.domain || case when p = 1 then '/' else '/guides/topic-' || p end,
       200, md5(lt.domain || p), md5(lt.domain || p), 'done', now(),
       (random() * 40)::int, 'Guide ' || p || ' about search topic ' || (p % 17),
       'Learn about search topic ' || (p % 17) || ' with practical steps and examples.',
       array['Guide ' || p], repeat('search ranking content keyword traffic page ', 120),
       repeat('search ranking content keyword traffic page ', 120),
       'https://' || lt.domain || case when p = 1 then '/' else '/guides/topic-' || p end,
       true, case when p = 1 then 0 else 1 + (p % 3) end, 'text/html', 720, 'en', true
from lt, generate_series(1, 150) as p;

insert into site_search_daily (id, user_id, site_id, day, query, page, device, country, clicks, impressions, position)
select 'ssd_lt' || lpad(lt.i::text, 3, '0') || lpad(d::text, 3, '0') || lpad(q::text, 3, '0'),
       lt.user_id, lt.site_id, current_date - d,
       'search topic ' || (q % 17) || ' ' || (array['guide','tools','checklist','tips','examples'])[1 + q % 5],
       'https://' || lt.domain || '/guides/topic-' || (2 + q),
       case when q % 3 = 0 then 'mobile' else 'desktop' end, 'usa',
       (random() * 30)::int, 50 + (random() * 900)::int, round((1 + random() * 40)::numeric, 1)
from lt, generate_series(1, 90) as d, generate_series(1, 40) as q;

insert into site_search_page_daily (id, user_id, site_id, day, page, clicks, impressions, position, final)
select 'sspd_lt' || lpad(lt.i::text, 3, '0') || lpad(d::text, 3, '0') || lpad(q::text, 3, '0'),
       lt.user_id, lt.site_id, current_date - d, 'https://' || lt.domain || '/guides/topic-' || (2 + q),
       (random() * 30)::int, 50 + (random() * 900)::int, round((1 + random() * 40)::numeric, 1), true
from lt, generate_series(1, 90) as d, generate_series(1, 40) as q;

insert into site_search_totals_daily (id, user_id, site_id, day, device, clicks, impressions, position, final)
select 'sstd_lt' || lpad(lt.i::text, 3, '0') || lpad(d::text, 3, '0') || dev,
       lt.user_id, lt.site_id, current_date - d, dev,
       (random() * 600)::int, 2000 + (random() * 20000)::int, round((5 + random() * 20)::numeric, 1), true
from lt, generate_series(1, 90) as d, unnest(array['desktop', 'mobile']) as dev;

insert into notes (id, user_id, site_id, note, kind)
select 'note_lt' || lpad(lt.i::text, 3, '0') || lpad(k::text, 2, '0'), lt.user_id, lt.site_id,
       'Seeded note ' || k || ' about search topic ' || k, 'note'
from lt, generate_series(1, 5) as k;

commit;

select count(*) as users from "user" where id like 'user_lt%';
select count(*) as pages from site_pages where site_id like 'site_lt%';
select count(*) as gsc_rows from site_search_daily where site_id like 'site_lt%';
