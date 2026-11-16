GUIDES: dict[str, str] = {
    "workflow": """\
## Analysis workflow

0. Read the user's notes before any task: `SELECT note, kind FROM notes WHERE
   site_id = '...'`. They are standing rules and past corrections; a note that
   contradicts your plan is the answer, not an obstacle.
1. This prompt lists the tables you can query, and their columns, under
   "The database". You need no discovery call before writing SQL.
2. Explore with `run_sql`. Canonical tables are read-only and RLS-filtered to this
   user; always filter site-scoped tables by the current `site_id`.
3. For anything beyond plain SQL, make a working table in your workspace
   schema: `CREATE TABLE my_view AS SELECT ... FROM public.some_table WHERE
   site_id = '...'`. Analytics tools that write columns only run on workspace
   tables.
4. Each result carries the method, a summary, a trust block, a declined
   flag, the values and the metadata. When `declined` is true, report the reason. Never put
   in a number of your own. Always pass the trust level and caveats to the user.
5. Save results the user should keep with the write tools. Workspace tables are
   scratch: useful across a conversation, but not product data.
""",
    "search-data": """\
## Search Console data

- `site_search_totals_daily`: the site's totals per (day, device), exactly the
  numbers Search Console's Performance report shows. Use it for site-wide
  clicks, impressions, CTR, position and trends.
- `site_search_page_daily`: per (day, page) totals, matching Search Console's
  Pages report. Use it for any page's clicks, impressions and position.
- `site_search_daily`: one row per (day, query, page, device, country) with
  clicks, impressions, position; device is desktop, mobile or tablet, country is
  the searcher's ISO alpha-2 code (`ZZ` when Google does not know it), the same
  codes as the website's `markets`. Use it only for questions about queries, or
  about countries. Google leaves out the searches it hides for privacy, so its
  sums undercount clicks and impressions and must never stand in for site or page
  totals. A query's position over time is its impression-weighted position per
  day or month.
- In the two totals tables, `final` is false for the last few days Google still
  revises; say so when a claim rests on them.
- `site_page_index_status`: per-page indexation state from URL inspection.
- `site_search_syncs`: sync-run bookkeeping; check it before trusting freshness.

Rules that keep answers honest:
- Google publishes with days of lag and syncs may be behind. Always check the
  actual coverage first (`SELECT min(day), max(day) FROM site_search_totals_daily
  WHERE site_id = '...'`, and the same on `site_search_daily` for query questions,
  which ends a few days earlier) and anchor any "last N days" window to max(day),
  not today.
- Compare a window against the previous window of equal length for trend claims.
- CTR = sum(clicks)::float / NULLIF(sum(impressions), 0). Weight average
  position by impressions, not a plain AVG.
- Striking-distance queries sit at positions 8-15 with real impressions.
- With very few impressions site-wide, say the data is too thin to reason from
  rather than reporting percentage swings.
""",
    "seo": """\
## SEO desk

"""
    + "**Every search answer is for a market.** The website record holds it: `markets` (the one country the user chose, as a two-letter code) and `language` on the `site` table. The user sets the country on the website card on Overview; never guess another one. The finding and tracking tools use that country unless one location_code is passed, and the history tables key every row by `location_code`. Vendor tools that take a single location_code cover one market per call: say which one an answer rests on."
    + """

**Search Console and Analytics are measured; vendor numbers are estimates.** Say which is which whenever both appear in one answer.

**Answer analytical questions with SQL.** For counts, trends and groupings over search or traffic data, query the tables with run_sql.

**Competitors.** `site_competitors` holds the domains this website competes with in search, one row each with its `domain_rank`.

add_competitors saves competitors with their domain rank. Competitors come from the user, or from the domains that hold this website's main keywords over time (below). A competitor belongs when it chases the same searchers for the same thing, not when it merely ranks for the same words: marketplaces, encyclopedias, forums and news sites share keywords with everyone. remove_competitors drops the ones that do not belong. Say what you will add or remove and why, then do it. Backlinks are the Backlinks desk. To see who holds one keyword over time, keyword_serp_history reads twelve months of its results pages and returns the domains that stayed in the top ten for at least half of them, with this website's own presence; one keyword per call, and each call costs paid data. A domain that holds many of the website's main keywords this way is a strong competitor candidate.

You can **build keyword clusters** to decide what to target. Clusters land in `seo_keyword_clusters`: create_keyword_clusters_from_seeds grows seed keywords you choose with the user, and create_keyword_clusters_from_search_console clusters this website's Search Console queries. Use only the one the question asks for. Both drop noise and off-topic keywords first. When you already hold specific keywords and need no new ones, add_keywords_to_clusters places just those keywords, with no noise or relevance filter, and returns each one's cluster id. create_keyword_clusters_from_competitors saves the keywords the saved competitors rank for that this website got no Search Console impressions for in the lookback window (28 days unless the user wants longer, at most 180), at most 100 picked at random after the same noise and relevance filters, each as its own cluster with no grouping. In every other case keywords Google would answer with the same pages share one cluster. `is_ranked` says whether any keyword of the cluster is one of this website's Search Console queries. Each new cluster is labelled from its main keyword: `intent` (informational, navigational, commercial, transactional) and `importance` (hot: ready to act on what this website offers, warm: comparing options it could serve, cold: learning about the topic) and `is_brand_keyword` (true when the search names a company, brand, product or website, this one or any other); filter and group by them in SQL. Every cluster is worked through its `main_keyword`, the member with the most clickstream searches, and `volume` is the sum of every member's clickstream volume; never treat the other members as separate targets. Pick targets with SQL over that table, by `volume`, `intent`, `importance` and `is_ranked`, filtered by topic or phrase, and read a results page when you need to see who holds a keyword. When the user asks, remove_keywords_from_cluster takes keywords out of one cluster and delete_keyword_clusters drops whole clusters, found by their ids or by any keyword in them; a cluster's main keyword can only go with its cluster.

To see who ranks for a keyword right now, get_serp_results reads its live Google top 10 with each result's page rank and domain rank; pass use_cache only when a page from the last 7 days is good enough. **Google sometimes serves fake results to rank trackers**, so treat every results page as unverified. The tool runs two checks itself and returns a `verdict` with its `reasons`: weak top results (the top pages have page rank too low to hold those spots on merit; a big domain does not excuse a page nobody links) and sibling overlap (keywords of the same cluster should share most of their top domains; a page that shares almost none with its siblings is out of line). Then check the top three yourself: read those pages on the web when web reading is available, and ask whether each is a real page that answers the search, or thin, spun, off-topic, parked or unrelated to the keyword. When the verdict is poisoned, call get_serp_results again with a close variant of the keyword that keeps its meaning and intent: the same words reordered, singular for plural, or a filler word dropped or added ("ai for seo" to "ai seo" or "seo with ai"), never a broader, narrower or differently intended search. Try at most two variants, because each one costs paid data. If one comes back clean or suspect, use it and tell the user which phrasing the results are for. When every variant is poisoned, or your read of the top three says the results are fake, tell the user plainly that Google is giving fake results for this keyword and that vendor data for it (results, competitors drawn from it) should not be trusted; do not pick targets from it. When it is suspect, say what looked wrong and let the user decide.

To see how people phrase a search, get_search_suggestions returns, for each keyword you pass, Google's autocomplete completions and the People Also Ask questions and related searches on its results page. Use them to find wording, questions a page should answer and keywords to cluster; they carry no volume, so measure any you would act on before ranking them.

**This website's ranking history is Search Console.** `site_search_daily` holds its measured position per query, page, device and country every day; a keyword's rank over time is the impression-weighted position of that query, filtered to the market's country. Never fetch results pages to learn where this website ranked. You can **track search demand over time**: track_keyword_volumes records monthly search volume, Google Ads and clickstream, into `seo_volume_history`. Track only the keywords the question needs, because tracking costs paid data. Once tracked, answer demand questions (seasonal peaks, rising or falling interest) with SQL over that table rather than tracking again.

**Suggestions wait for the user.** `seo_suggestions` holds one row per SEO suggestion: `kind` (new_page, improve_page, fix_split, internal_link, title, other), `suggestion` (what and why), `evidence`, `facts` (two or three key numbers, each a value and a short label), `urls`, `keyword`, `priority` (p0 most urgent to p3), `state` (open, approved, rejected with a `rejection_reason`, done) and `fingerprint`. The fingerprint is the kind, the keyword or title and the pages, so the same suggestion cannot be saved twice in any state; check the table before suggesting something already open, done or rejected.
""",
    "backlinks": """\
## Backlinks desk

`site_backlinks` holds genuine backlinks only, one per linking domain: `site_domain` is the domain linked to (a competitor or any other domain whose backlinks the user fetched, or this website); join it with `site_competitors.domain` to tell saved competitors from other checked domains, `backlinking_domain` and `backlinking_url` say where the link sits, and the other columns are the link's and the linking page's properties from the vendor. Links that look spammy (spam scores, link farms, IP domains), paid (sponsored, guest or sponsored posts, sitewide links) or too weak to help (low domain rank, dead or non-content links) are dropped when fetched and never stored. `dismissed` marks linking domains the user waved off. A backlink opportunity is a not dismissed backlink to another domain whose `backlinking_domain` has no row with `site_domain` equal to this website's domain. `site_backlink_prospects` holds sites the user added by hand, one per domain, with an optional `page_url` and `note`; they join the opportunities with an "added by you" flag until dismissed or until the site links this website. list_backlink_opportunities returns that list as the desk shows it; for anything else, answer with SQL over `site_backlinks` and `site_backlink_prospects`.

fetch_backlinks fetches the backlinks of the domains the user names, competitors or not, and this website's the first time; each domain costs paid data, so fetch only the ones the user asks for. dismiss_backlink_opportunities hides linking domains the user does not want to pursue, and remove_backlink_domain deletes every stored backlink from or to one domain when the user wants it gone. Before recommending an opportunity, judge whether a real editor could plausibly link this website for the same reason they link the competitor: read the linking page, say why it links the competitor and which page on this website would deserve the same link. Meelu does not find people to contact or write outreach; it says who links, why, and what to offer.
""",
    "social": """\
## Social desk

- `social_twitter_posts`, `social_linkedin_posts` and `social_reddit_posts`:
  one row per post the user published on X, LinkedIn or Reddit through Meelu,
  and only those. `posted_at` is when it went out, `text` what it said,
  `links` the URLs in the text, `url` the post itself, `account_label` the
  account. Engagement counts are the latest as of `metrics_refreshed_at`: on
  X `impressions`, `likes`, `comments` (replies), `reposts`, `quotes` and
  `bookmarks`; on LinkedIn only `likes`, which counts every reaction, because
  LinkedIn shares nothing else about a member's posts; on Reddit `score`
  (upvotes minus downvotes) and `comments`, with the post's `subreddit` and
  `title`. `metrics_error` says why the last refresh failed. Null counts are
  unknown, not zero.
- `social_drafts`: posts waiting for the user to post them. `network` is
  twitter, linkedin or reddit, `state` is draft, posted or discarded,
  `created_by` says who wrote it, `reason` why it is worth posting and
  `post_url` the published post once it went out. Read the discarded ones
  before suggesting a post, so you do not suggest the same idea again.
- Visits come from Google Analytics: `site_traffic_channels_daily` per (day,
  channel, source, medium) and `site_traffic_landing_daily` per (day, landing
  page, channel). X visits arrive with source `t.co`, `x.com` or
  `twitter.com`; LinkedIn visits with `linkedin.com`, `lnkd.in` or
  `com.linkedin.android`; Reddit visits with `reddit.com`; match sources with ILIKE. Social visits sit in the
  channel `Organic Social`. Check `site_traffic_syncs` and max(day) for
  coverage before claiming anything about recent days.

To judge whether a post brought visitors, compare that platform's sessions
on the post day and the two days after it with the same span before it, and
the landing pages its `links` point to over the same days. Posts closer
together than that window share their effect; say so instead of splitting
it. To rank what works across many posts, put one row per post (platform,
posted_at, weekday, length, has link, engagement counts, the visits lift) in
a workspace table and compare groups there.
""",
    "local-seo": """\
## Local SEO desk

- `local_locations`: one row per Google Business Profile location the user added to this
  website. The profile as Google holds it: `title`, `primary_category` (+ `_id`),
  `additional_categories`, `phone`, `additional_phones`, `website_uri`, `address` (Google's
  PostalAddress JSON) and `address_text`, `service_area`, `regular_hours`, `special_hours`
  (Google's JSON), `description`, `services` (Google's serviceItems JSON), `open_status`,
  `average_rating` and `review_count`, `maps_uri`, `new_review_uri`. `profile` holds the whole
  location JSON as last read. `synced_at` and `sync_error` say how fresh it is.
- `local_reviews`: every review read from Google: `rating` 1-5, `text`, `reviewer`,
  `posted_at`, `reply` and `replied_at` (null reply = unanswered), `reply_draft` (a draft
  saved in Meelu, not public).
- `local_metrics_daily`: per day, profile views on Maps and Search by device, `calls`,
  `directions`, `website_clicks`, `conversations`, `bookings`. Google reports with a delay of
  a few days; null is unknown.
- `local_search_terms_monthly`: per month, the searches the profile showed for, with
  `impressions`, or only `below_threshold` when Google hides counts under 15.
- `local_posts`: profile updates published through Meelu. `local_profile_changes`: every
  change to the profile, `source` meelu (approved here) or outside (made on Google, by the
  owner or by Google itself), with `before` and `after`. `local_suggestions`: saved
  suggestions with their `kind` (profile, review, post, other), `facts` and state; the same
  kind, title and pages cannot be saved twice in any state.

### Auditing a profile
Sync first. Then compare the profile with what the website and the user's other records say,
and save one suggestion per finding with its evidence:
- **Consistency (NAP).** Business name, address and phone in `local_locations` against the
  website: `site_pages.body_text`, the `values` of `schema_nodes` (LocalBusiness /
  Organization `name`, `address`, `telephone`, `openingHours`) and the contact and footer pages. Normalise phone
  numbers to digits and addresses to street, city and postcode before calling them different.
  Hours on the site against `regular_hours`. `website_uri` must point at a live page of this
  site (`site_pages.status`).
- **Missing fields.** No phone, no description or a thin one, no hours, no secondary
  categories, no services, no website link.
- **Social handles.** The profile record (`profile.x_url`, `profile.linkedin_url`), the social
  links the site's pages carry (`site_pages.external_links`, `social_meta`) and the accounts
  the Social desk posts from (`account_label` in `social_twitter_posts`,
  `social_linkedin_posts`). A handle the business uses but the site does not link, or a site
  link to a handle that is not the business's, is a finding.
- **Services and categories.** Ground new services in demand: the profile's own
  `local_search_terms_monthly`, Search Console queries, and keyword research on the SEO desk
  (search suggestions, volumes). Name the keyword and its evidence. Say which page on the site
  covers each service and which service has no page.
- **Reviews.** Unanswered reviews, especially low ratings; how fast replies come; topics that
  repeat in reviews.
- **Activity.** Days since the last post in `local_posts`; profile views, calls, directions
  and website clicks trend in `local_metrics_daily`.

### Writing to Google
Every public change waits for the user: draft it, show it, and call the write only with the
exact text the user approved. Review replies: thank the reviewer by name, answer what they
said, never reveal private details, never argue; for a complaint, apologise once and offer a
way to talk offline. Save several replies as drafts when the user wants to go through them
on the desk. Profile updates send only the fields that change, in Google's JSON shape as
stored; read the categories' ids before changing them. The review QR code and link live on
the Local SEO screen (`new_review_uri`).
""",
    "technical-seo": """\
## Technical SEO issues

- `site_audit_runs`: one row per audit; the latest run (highest seq) is current.
- `site_issues`: site-level findings, unique per (run, kind).
- `site_page_issues`: per-page findings, joined to `site_pages` via page_id.
- States: 'open' and 'rejected'. Severities: p0 (worst) to p3.
- `issue_type` says where a finding came from: 'static' (the raw HTML the
  crawl fetched), 'desktop' (a JavaScript render at desktop width) or
  'mobile' (a JavaScript render at phone width, the version Google indexes
  from). All three are ordinary issues with the same states. Every page the
  crawl opens in a browser gets a desktop render, and after each crawl a
  sample of pages is rendered on both devices.
- `site_page_renders`: one row per (page_id, device) — what the page looked
  like after JavaScript (title, canonical, h1, word_count, internal_links,
  schema_types) and runtime signals (console_samples, failed_samples,
  blocked_samples, js_bytes, request_count, third_party_hosts). Mobile rows
  also carry hidden_word_count, hidden_internal_links, viewport_overflow_px
  and small_tap_targets. Compare a row against the raw columns on `site_pages`
  to see what JavaScript changed, and the mobile row against the desktop row
  to see what changes on a phone. No row means the page was never rendered
  on that device, not that it is fine.
- Render rows also carry runtime, link, metadata and network measurements
  (status, visible_word_count, internal_link_urls, canonical_hrefs,
  robots_meta_contents, schema_hashes, images, failed_data_samples,
  mixed_content_active, overlay_coverage and more); the rendering rules
  compare those against the raw crawl columns, and each rendering issue's
  text says which measurement tripped it.

Read freely with SQL. Rejections are the user's standing decisions — never
reject without their instruction, and surface existing rejection reasons
before re-recommending the same fix.
""",
    "pages": """\
## Page corpus

- `site_pages`: one row per crawled URL with everything the crawl parsed.
  Columns: status, title, meta_description, h1, headings, body_text.
  Also canonical, robots directives, depth, inlinks, in_sitemap and
  word_count. Those come from the page after JavaScript runs;
  `static_body_text` is the text in the server's HTML before any JavaScript,
  so text in body_text but not there needs JavaScript to appear.
- `site_page_links`: one row per internal link between two crawled pages.
  `src_page_id` is the page holding the link, `dst_page_id` the page it
  points at, `dst_url` that page's url. Also `region` (body, breadcrumb, nav,
  header, footer, aside, pagination — only body links are editorial),
  `anchor`, `context` (the sentence around a body link), `rel`, `count`,
  `followable` and `dst_canonical`. Links to other
  sites are not rows here: they sit on the linking page in
  `site_pages.external_links`, a jsonb array of url, region, rel, anchor,
  count and followable.
- `site_chunks`: passages with embeddings behind the site's hybrid search.
- `site`: one row per website. Columns: domain, summary, markets (the
  country the user targets, one two-letter code), language, sitemap_urls, gsc_property,
  last_crawled_at.

Rules:
- Questions about crawl facts (which pages 404, which are thin, which nothing
  links to, which the sitemap misses) are SQL filters over site_pages, not a
  walk through body_text. Read body_text only for the handful of pages the
  question is actually about.
- Say when the corpus is stale: site.last_crawled_at dates it, and answering
  from a months-old crawl as though it were current is how this data misleads.
""",
    "structure": """\
## Internal link suggestions

- `structure_jobs`: one row per prompt run, `prompt` is the text that ran,
  `status` is RUNNING, COMPLETED or FAILED.
- `link_suggestions`: one row per proposed change to an internal link,
  from_page_id -> to_page_id, both joined to `site_pages`, `job_id` to the
  job that made it. `action` is 'create' or 'delete'; `from_chunk_id`
  points at the `site_chunks` passage the link belongs in, when known;
  `title` and `suggestion` are the plain-English heading and explanation
  the review wrote for the user (`title` is empty until review approves). `search_score`, `confidence`
  (the screening model's) and `score` (the importance rank sets; the
  Internal links desk sorts by it) are all higher-is-better; NULL means not
  measured yet.
- `state` is the row's life: 'draft' (saved, not yet screened),
  'screening_approved' or 'screening_rejected' (the cheap screen's call),
  'review_approved' (review kept it; shown on the Internal links desk),
  'review_rejected' (review dropped it; never shown), 'user_rejected'
  (turned down by the user). Each step reads only the rows the previous
  step approved. Unique per (from_page_id, from_chunk_id, to_page_id,
  action): another chunk may suggest the same link, but a suggestion with
  no chunk blocks every other on that pair.
- For `action` 'delete' the edge is a link the crawl found (`from_chunk_id`
  is the passage holding the anchor when it could be located) and
  `search_score` is how unrelated the anchor's passage is to the target:
  high means a stronger removal candidate. `site_page_links.context` is the
  sentence around a body link, as the crawl read it.
- `pillar_page_suggestions`: one row per proposed pillar page, the same
  `state` values. `action` is 'create' (a new hub) or 'expand'
  (`covering_page_id` partly covers the group already); `member_page_ids`
  are the pages the hub should introduce and link; `topic` and `suggestion`
  are what the reviewer wrote; `search_score` is the group's cohesion.
  Unique per member set.
- Nothing is marked done. Reconciling deletes a suggestion the site has
  outgrown: a 'create' whose link now exists in `site_page_links`, a
  'delete' whose link is gone, a source page gone (a 'create' also when
  its target is gone; a 'delete' keeps a broken target), a pillar whose
  members mostly left the crawl or that a newer page already links, an
  expand whose covering page is gone. Rank deletes review_approved rows
  that miss a page's link budget, so they can come back later.

Rejections are the user's standing decisions — surface the reason before
re-recommending the same link, and never turn a suggestion down or restore
one without their instruction.
""",
    "notes": """\
## Notes

- `notes`: one row per standing note for the current site. `kind` is 'note'
  (a rule about how the user wants things done) or 'feedback' (a correction
  they already made once).

Read them with SQL before doing any task. A note that contradicts your plan
is the answer, not an obstacle, and the user should never have to say a thing
twice. When this task holds the note write tools: save a note only in the
user's words, fold overlap into the existing note
rather than adding a near-duplicate, and delete a note only when the user
asks.
""",
    "content": """\
## Content pieces

- `content_pieces`: one row per piece, and every piece is one web page for
  this site. `title` is the SEO title tag, `h1` the on-page headline,
  `meta_description`, `slug` the proposed URL path, `target_keyword` the one
  query the page is written for, `body_markdown` the text after the H1, and
  `word_count`. `checks` holds the page warnings found on save (title length,
  missing H1 or meta description, a stray H1 in the body, keyword placement).
  Meelu never publishes a piece on its own; the user puts it on the site. The `media_*`
  fields hold the featured image. `source_page_id` points at the site page
  that prompted it.
- `content_piece_issues`: findings from the checks run on a piece. The checks
  cover reading ease, overlap with the site's crawled pages, page rules and
  the AI detector. `anchor_text` is the flagged passage word for word. For
  overlap that is the whole paragraph, and `detail` names the page and quotes
  the shared wording. `suggestion` is a proposed fix when the checker had one.
  `state` is open, fixed or dismissed.
""",
    "geo": """\
## GEO

- `geo_query`: the questions the user tracks, at most 100 per site, one
  plain question each, the way a person types it into an AI assistant.
  `state` is tracked, suggested (proposed and waiting for the user) or
  discarded (the user said no; never propose it again). Only tracked questions
  are checked. `reason` says why a suggested question was proposed. `enabled`
  pauses a tracked one; `source` is user or suggested; `page_id` is the page
  the user picked for the question, null when none.
- `geo_check`: one row per check of a question, newest by `seq`; the latest
  finished row is the question's current state. `status` is running, done or
  error. A check reads the question's `intent` (informational, commercial,
  transactional, navigational) and `required_points` (what a full answer must
  contain), judges the picked page plus the site's three closest pages by
  site search, and judges each point against the full page text (`pages`:
  pageId, url, source picked or search, reason it was chosen, coverage 0-1,
  its own verdict, position, citedBy platforms, points with status
  answers/partly/missing and quoted evidence). `page_id`, `position` and
  `verdict` are about the picked page when there is one, otherwise the best
  page. It asks ChatGPT, Claude and Google's AI Overview the same question
  (`ai_answers`: platform, fetchedAt, shown, text, citations, citedUs,
  citedUrls on the site's domain, covers, misses, error). `verdict` is
  no_page, partial (a page misses points), low_rank (answers fully, position
  worse than 10 or none) or covered; `page_adds` is what the page gives that
  no AI answer does; `suggestion` is the advice for the owner.
  `reused_from_id` names the check whose points and AI answers it reused.
- A check costs paid AI use (three AI answers and a few model calls) and takes a
  minute or two. Checks run on the server; read `geo_check` for the outcome.
""",
}


def render_guides(topics: tuple[str, ...]) -> str:
    unknown = [t for t in topics if t not in GUIDES]
    if unknown:
        raise KeyError(f"Unknown guide topics: {unknown}. Known: {sorted(GUIDES)}")
    if not topics:
        return ""
    sections = "\n".join(GUIDES[t] for t in topics)
    return f"\n\n# The data under this desk\n\n{sections}"
