We have four components

1. api : the backend (Python, FastAPI, SQLAlchemy, Alembic, uv-managed). Stores data, owns the schema, exposes the REST apis, and runs the embedding worker as its own process. The apis serve the UI; the agent does not read through them.
2. agent server : `api/src/agent`, a second entrypoint of the same codebase (`src.agent.app`, the `agent` compose service, MCP over streamable HTTP at /mcp). It gives the agent direct SQL over Postgres (RLS-scoped, read-only on canonical tables, a per-user workspace schema for derived work), the deterministic analytics algorithms, guide prompt tools, and each desk's write tools — a desk's `tools.py` registers on the shared FastMCP instance and calls that desk's own service.
3. dashboard : web UI (Next.js frontend only; every /api path it serves is a rewrite to api).
4. agent runner : `api/src/agent_runner`, a third entrypoint of the same codebase (`src.agent_runner.app`, the `agent-runner` compose service). It runs the agent tasks the dashboard launches on the Python Claude Agent SDK and streams them to the browser; see "Agent scoping lives in the harness" below. It also writes the site description of every website that has none.
The Electron desktop app was removed; its code is on the branch `desktop-app-archive`. Meelu is web-only. The agent harness runs on the server (the agent runner above), and so do the Google sync and the crawler. The Google sync is `api/src/google_sync`, its own process (the `google-sync` compose service, `python -m src.google_sync`). Each website connects its own Google Search Console and Google Analytics through Composio-managed Google sign-in, stored as `connected_app` rows in the `sources` group (`connected_apps/catalog.py` `SOURCES`, which the agent's desks never list). The worker queues a `schedule` sync once every `MEELU_GOOGLE_SYNC_EVERY_HOURS` (24) for each site with an active connection (GA4 only once `ga_property` is chosen), claims every queued `site_search_syncs` / `site_traffic_syncs` row, and calls Google's own APIs through Composio's proxy (`composio.proxy`) with the queries the desktop app made, writing through the `site_search` and `site_traffic` services. The first sync backfills 16 months; later ones fetch only the days after the last stored one and never delete older days, so history keeps growing past Google's window. The crawler: `api/src/crawler_worker` is its own process (the `crawler` compose service, `python -m src.crawler_worker`, Dockerfile target `crawler` with Chromium). It queues a `schedule` crawl for every active site whose last crawl is older than `MEELU_CRAWL_EVERY_HOURS` (24), and it claims every queued `site_crawl_jobs` row, so an on-demand crawl is just `POST /api/v1/site/crawl-jobs`. It reads pages with Crawlee's `AdaptivePlaywrightCrawler` (plain HTTP first, a headless browser when a page needs JavaScript; every page field comes from what the crawl read, except `static_body_text`, which is always the text in the server's HTML before JavaScript and equals `body_text` when no browser was needed), skips any page read in the last `MEELU_CRAWL_SKIP_RECENT_HOURS` (12) on every trigger, refuses private and reserved addresses, sends the site's `crawl_token` as `X-Meelu-Crawl`, and saves through the `site_pages` and `crawl_jobs` services directly, never HTTP. Each saved page whose SEO fields, text or followable internal links (`internal_link_urls`) changed gets a row in `site_page_versions` (`changed_fields` names what moved), so a page's history is kept, not only its latest state; that table is what change-impact analysis joins with Search Console and GA4 data. A page's "before" state is its latest version, not its `site_pages` row. Versions outlive the page: removing a page (prune or delete) writes a final `removed` version and leaves `page_id` null, and when the URL comes back its first version is marked `returned` and the earlier history is re-attached to the new page. The crawler also writes the render diagnostics in `site_page_renders` (area `api/src/page_renders`); there are no render jobs. Every page the crawl opens in the browser saves its desktop diagnostics from that same load, and after each crawl the worker renders a sample (`MEELU_RENDER_SAMPLE`, 50 per device, chosen by page type, depth and inlinks, skipping pages unchanged since their last render) on mobile and desktop as Googlebot. The in-page measurement scripts are `api/src/crawler_worker/scripts/*.js`.

Every shared third-party data vendor (DataForSEO, and whatever comes next) lives in the api under `api/src/providers`, keyed by ONE server-side account per vendor (`DATAFORSEO_*` in settings). One facade per domain (`seo_data`, `web_search`, `json_data_extractor`) holds an ordered adapter list — primary first, fallbacks after — and the user never picks a vendor. `ProviderFacade.fetch` is the only path to a vendor: it fingerprints each adapter's exact vendor query (sha256) and looks it up in `provider_cache` first, where the vendor's raw JSON response is stored, otherwise walks the adapters in order, caches the response with a per-capability TTL (keyword data, live organic SERPs and web searches pass no TTL and are not cached; Google Maps results and other businesses' profiles and reviews for the Local SEO desk are cached 15 days, and a scan passes `skip_cache` only when the user asks for fresh data; the SEO desk keeps the search volume it tracks in `seo_volume_history`, and the site's own ranking history is its Search Console data in `site_search_daily`), and logs the call and its vendor cost in `provider_call`. Each account is on a plan (`api/src/subscription`, the tiers in `plans.py`, paid plans through Dodo Payments subscriptions): the plan sets the desks, websites, pages kept per website and the credits added each billing month. Credits (`credits.py`, 1 credit = $0.01 of logged vendor cost) pay only for outside paid services: every call logged in `provider_call` and `llm_call`, background work included; crawling, audits, Google sync, embeddings and the app itself never use credits. The balance lives on `account_subscriptions` in two buckets, plan credits (carried over up to `PLAN_ROLLOVER_MONTHS` of the plan's grant) and extra credits (Dodo credit packs and admin grants, never capped or expired); usage spends plan credits first, and every grant is a row in `credit_grants`. At zero, all external-cost work stops (background runs skip as `no_credits`). The seo-data facade is exposed as MCP tools tagged `meelu/provider` on the agent server; the web-search facade (the Parallel Search API, `PARALLEL_API_KEY`) is the agent's `web_search` tool on the same server. Meelu does not watch other people's social posts or find people to contact. GA4 and GSC stay user-specific. The user's own email, CMS and CRM accounts connect per website through Composio in `api/src/connected_apps` (one server key, `COMPOSIO_API_KEY`): each category is a desk (`email`, `cms`, `crm`, `docs`, `community`, `issues`) loaded with `add_desk`, and the Connections screen connects and disconnects them; only the tool slugs `catalog.py` lists are callable. Their writes save drafts, records or new pages the user approves and never send or publish on their own: the `community` desk publishes a post or reply the user approved on Reddit where they picked, the `issues` desk creates an issue, comment or issue link the user approved in a GitHub, Linear or Jira project they picked, the `email` desk sends an approved Outlook draft or email through the user's own Resend account (one email, or one approved batch), the `cms` desk publishes a live Webflow item only when the user asks for it, and the `crm` desk only adds contacts the user approved. The Social desk (`api/src/social`) is not a generic connected-app desk: X and LinkedIn connect as `connected_app` rows in the `social` group (`catalog.py` `SOCIAL`), and every text post the user approves is published through the desk's service and saved in `social_twitter_posts` or `social_linkedin_posts`. Its engagement numbers are refreshed in the background whenever the dashboard reads the post or its list and they are older than 15 minutes, with no cron; the agent relates posts to the GA4 visits per source in `site_traffic_channels_daily`. The Local SEO desk (`api/src/local_seo`) is not a generic connected-app desk either: Google Business Profile connects as a `connected_app` row in the `local-seo` group (`catalog.py` `LOCAL_SEO`), the user adds one of the account's locations to the site, and the desk syncs its profile, reviews, daily performance and monthly search terms into the `local_*` tables whenever the dashboard reads a location older than 6 hours, with no cron. Profile updates, review replies and profile posts go to Google only as the user approved them, and every profile change (from Meelu or made on Google) is logged in `local_profile_changes`. The agent audits the profile against the site's pages, the profile record and the Social desk's accounts with SQL, loads the SEO desk for keyword research, and saves findings in `local_suggestions`. The review QR code encodes the profile's review link. Page classification (`api/src/site_page_llm_extraction`) runs on the server: when a crawl settles as completed, a background loop walks every page whose content hash has no fresh row and asks the `json_data_extractor` facade (a DeepSeek model through OpenRouter's chat completions endpoint, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`) a fixed set of choice questions; add a question there to extract more per page.
The Content desk writes and checks web pages for the user's own site only: each piece carries a title, H1, meta description, slug, target keyword and body. It does not write social posts. Meelu never publishes a page on its own or tracks where a piece went; the user puts it on the site, by hand, from a draft the CMS desk saved in their CMS, or by asking the CMS desk to publish it live in Webflow. The writer loads the Internal links desk with `add_desk` to pick the keyword and the internal links from the crawled pages and their Search Console queries.

## The website is its own project

`website/` is the marketing site at www.meelu.tech and the docs at docs.meelu.tech
(one Next.js app, deployed on its own by Coolify from this repo with base
directory `/website`; the docs host is rewritten to the `/docs` route). It lives in this repo
only so its copy can change in the same PR as the product. It is not part of
the product and shares no code with it.

- Never import from `dashboard/`, `api/` or any other folder outside
  `website/`, and never import from `website/` in them. No relative paths that
  climb out, no path aliases, no workspace packages, no symlinks.
- When the website needs something the product has (a component, a type, a
  logo, a price), copy it into `website/` and let the copies drift.
- `website/` keeps its own `package.json`, lockfile, `Dockerfile` and
  `node_modules`. It must build with only `website/` as the Docker context.
- Product copy on the site (desks, pricing, what Meelu does and does not do)
  must match the product. When a change makes a website claim false, fix the
  website in the same PR.

## Meelu suggests, the human decides

Meelu is a helpful tool, not a replacement for the person using it. It does not
try to take the human out of the loop, and it cannot: the human has judgement
and taste that an LLM does not. Meelu's job is to observe the site and the data,
point at what it found and explain why it matters. Deciding what to do about it
is the human's job.

A tool that tries to do everything becomes bloated and does random things. A
tool that makes a grounded suggestion and knows its limits stays useful. For
example, when several pages split one search query, Meelu suggests a pillar
page, names the query and says what each existing page adds. It does not
rewrite, retitle, merge or redirect those pages on its own. Whether to refocus
a page, merge it or leave it alone is a call for the owner.

- Every automated step ends in a suggestion the human can approve, edit or
  reject. It never ends in a silent change to the user's site or content.
- A suggestion carries its evidence (the data it came from, the pages
  involved, the reason) so the human can judge it quickly.
- Before adding a feature that acts for the user, ask whether it should only
  suggest instead. Default to suggesting.

## Agent scoping lives in the harness, not on the MCP server

The agent server is one plain MCP server. It registers every tool once and
`tools/list` returns all of them, every time, to every caller. It does no
per-desk filtering, reads no scope header, and knows nothing about which desk
launched a task. Each tool carries two facts in its MCP `_meta`: `meelu/desk`
(the desk that owns it, absent for shared tools) and `meelu/writes`.

The scope API (`GET /api/v1/agent/scope`) is the only source of scope: the
system prompt, the tables and guides, the authorised writes, and the desks the
model may add. It never lists read tools and never needs the tool catalog.

The agent runner (`api/src/agent_runner`, entrypoint `src.agent_runner.app`,
the `agent-runner` compose service, routes under `/api/v1/agent/runner` that the
dashboard proxies to `MEELU_AGENT_RUNNER_URL`) is the middleware that joins the
two, on the Python Claude Agent SDK. Per task it opens ONE `ClaudeSDKClient`
session (streaming input, one CLI process) and keeps it alive across the user's
turns. Before the model runs it fetches the scope, reads the tool catalog once
and computes the allowed set (shared reads, plus reads tagged with a loaded
desk, plus the scope's writes). The CLI never connects to the agent server: it
talks to an in-process MCP server (`meelu_server.py`) that lists only the
allowed tools and forwards calls over one kept-alive connection. Hiding with
`deny` or `disallowedTools` does not work: the CLI still sends every schema to
the model. `add_desk` and `remove_desk` are local tools that only change the
session's desk list; the runner fetches the scope again, widens or narrows the
listed set, sends `tools/list_changed` for the in-process server, and
continues the same session. Never add per-desk logic to the MCP server, never
open a second MCP connection per desk, and never re-handshake on an ordinary
turn.

The CLI runs with `strict_mcp_config`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`,
`CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS=1`, no setting sources, no built-in
file, shell or web tools (only the `reader` subagent, which holds the task's
read tools), a scrubbed environment, and a per-user home and config directory
under `AGENT_RUNNER_DATA_DIR`. Model calls go through the api's `/api/v1/llm`
gateway with the user's runner API key, so they use the account's credits.
Every user chat runs on the server's default model; only an agent definition
can override it. Sessions
live in the runner's memory: run exactly one replica.

## The agent server owns all analytics

analytics-mcp (the local stdio/DuckDB CSV tool the `api/src/data_analytics/algorithms`
package was copied from) is **not part of this project** — it lives one
directory above the repo as its own thing. Everything analytical here is the
agent server's job.
Never re-import analytics-mcp, add it as a dependency, or extract a shared
algorithm package to deduplicate against it: the copies diverge freely, and
coupling this repo to an external tool's release cycle is worse than any
duplication. There is no CSV upload and no local analytics server: the
analytics tools run on the agent server over the site's own tables, and only
the Analytics desk lists them (other scopes reach them through `add_desk`).

## Nothing is in production

There is no deployment, no users, and no database anywhere that has to survive
a change. **Do not write backward-compatible code.** When something is wrong or
obsolete, change it outright:

- Rename and drop columns and tables freely. No deprecation window, no
  keeping a dead column "so old rows still parse".
- No compatibility shims, no `legacy_*` fallbacks, no reading both an old and
  a new shape. One shape, the current one.
- When a feature is cut, delete it — the table, the API routes, the service,
  the MCP domain and the comments that reference it. Leaving a table behind
  "just in case" is what makes the schema unreadable.

## A desk owns one vertical slice, and nothing outside it

A desk is its tables, the API routes over those tables, and the `tools.py` whose
MCP tools call only that desk's service. That is the whole of it. **No tool reaches into
another desk's data.** If a capability needs rows from somewhere else, it is not
that desk's tool — it belongs in the domain that owns the rows, or in a domain
of its own.

The temptation is always the same: a desk needs one field from a neighbour, so
its tool joins across. Then the neighbour renames a column and a tool three
desks away breaks, for a reason nothing in its own directory explains. A desk
whose slice is vertical can be read, changed and deleted on its own; one that
reaches sideways cannot be read without reading everything.

The agent is what crosses desks, not the code. It already holds every read tool
it was scoped. Combining them is the agent's job and it needs no help: a question
that spans two desks is answered with SQL over both desks' tables and the
analytics tools in the same turn. **Do not write a tool to pre-combine what the
agent can combine itself.** The Analytics desk is the example to copy — its
domain saves insights, and reads nothing it does not own.

## Bulk data stays in the database, never in tokens

A tool that hands rows to the model is bounded by what a conversation can hold.
Anything that could be thousands of rows — the page corpus, a link graph, a
keyword export, Search Console history — does not come back as data. The agent
shapes it with SQL into a table in its per-site workspace schema, and the
analytics tools on the agent server read that table by name. The model sees a
table name, a row count and the computed result; the rows never enter its
context. Workspace tables nobody has used for 12 hours are dropped by the agent
server's sweep.

The consequence is a rule about where analysis lives: **a desk that owns data
does not answer analytical questions about it.** Counting, averaging, grouping,
trends and "which section has the most of X" are endless, and each one answered
in-desk costs another walk through the corpus. The desk names the Analytics
desk; it does not page through its own tables to compute a number.

## Never write comments in code

Do not add comments unless the user explicitly asks for them. Not a header
block, not a "why this is here" line above a function, not a section divider.

The code is read by agents far more than by people, and a comment is the one
thing in the file that nothing verifies. Types are checked, tests run, dead
imports get flagged — a sentence claiming a deleted surface still exists
survives every one of those and is believed by the next model to open the file.
A wrong comment does not fail loudly; it just seeds a false premise. That is
the same failure documented below for tool names, except it applies to every
claim in every file.

Name things so the code says it. If a line genuinely cannot be understood
without prose, that is a signal to rename or restructure, not to annotate.

Load-bearing pragmas are not comments in this sense and stay:
`// eslint-disable-*`, `@ts-expect-error`, `biome-ignore`, `prettier-ignore`,
shebangs.

## Never name a tool you are not certain is there

**Default to describing the capability, not naming the tool.** Write "the
website record", "the desk that reads pages", "save it once the user agrees" —
not `meelu_website_details`, not `seo_study_start`.

A prompt is written once and then read by every agent that inherits it, and the
tool list underneath it changes constantly: domains get split, tools get
renamed, a scope narrows its `toolsets` and two thirds of the surface
disappears. A named tool that is no longer registered does not fail loudly. The
model believes the sentence, tells the user it cannot do the thing, and points
them at a tool that does not exist — which reads as the agent being obstinate
rather than the prompt being stale. That has already happened here: the profile
agent refused to read a website and referred the user to a tool it had never
been given.

The exception is narrow: **you may name a tool the prompt actually instructs
the agent to call, and only if the scope guarantees it is there** — its own
`writes` (the harness passes those as `MEELU_SCOPED_WRITES`), and reads whose
domain the scope lists in `toolsets`. A step the model must actually perform —
"read the method first", "save it once with X" — needs the real name, because
"there is a tool for this somewhere" is not something a model can act on.

Naming a tool is therefore a PROMISE that the scope registers it. Anything the
prompt merely mentions in passing — another desk's tools, a capability you are
pointing at rather than invoking — gets described, never named.

When a prompt needs to send the user somewhere else, name **the desk or the
screen**, not the tool: "that lives on the website card on Overview", "auditing
pages is the Technical SEO desk". Those survive a rename; tool names do not.

### Migrations

Tables are declared in `api/src/models`, one class per table, and every
schema change ships as an Alembic revision under `api/alembic/versions`
(`cd api && uv run alembic revision --autogenerate -m "<what changed>"`,
then `uv run alembic upgrade head`). The `migrate` compose service runs
`alembic upgrade head` before anything that reads the database starts.

Because nothing is deployed, squashing is always available: collapse the
revisions into one baseline, then `docker compose down -v` and rebuild from
empty. Prefer that over accumulating migrations that only ever run against
throwaway databases.

### Local database

Postgres is published on loopback at `POSTGRES_PORT` (5434 — 5432 and 5433 are
taken by other projects on this machine), straight from `docker-compose.yml`.
A plain `docker compose up -d` is enough for TablePlus or psql to connect:

```bash
psql postgres://craftmate:$POSTGRES_PASSWORD@localhost:5434/craftmate
```

### Basic Implementation Architecture.
1. Database tables for a entity. we define tables in api/src/models, one class per table, and migrate with Alembic (api/alembic).
2. Each feature is a package under api/src (e.g. api/src/site_pages) with endpoints.py (thin, no business logic), service.py (business logic; may commit at safe checkpoints of long operations), repository.py (db access only, flush not commit) and schemas/ (pydantic). get_db owns commit/rollback.
3. api/src/app.py mounts the feature routers under /api/v1; the dashboard frontend depends on the response JSON shapes, route paths, the `x-api-key` contract and the `x-meelu-site` header.
4. The agent reads those tables through the agent server's direct SQL surface (`api/src/agent`, RLS-scoped, read-only on canonical tables); writes go through each desk's `tools.py`, which calls the desk's service directly — never raw SQL, never HTTP back to the api.
5. dashboard/src/app/dashboard is a frontend UI.

### Adding a new feature. Strictly follow this.
1.Define the scope of feture with developer human.
2. Decide what tables to create and columns in those tables. this defines what data for a particular feature we will store in database
3. implement the database schema, ask user for review.
4. implement repository and service and api for crud operations. test all apis are working by writing integration tests.
5. decide the scope of mcp tools to expose with human and then implement them.
6. implement the dashboard changes.

### Guidelines
repository file should simply contains the crud operation on db tables. It shoudld not have any domain logic.
each subfeature should be a package with its service and repository file.
service code should contain the business logic related to that, the pacakage can also contain some extra files that are imported by service
to avoid have service file too large.
e.g refer api/src/keys , api/src/sites for the shape.

### writing the apis 
Idea is simple.. If we have a table A. we try to write four types of api.
Get --> get a particular row by id, or other unique element. e.g page url. so we can have multiple get apis based on what unique elements we have.
post -> add a new entry by id
update --> update the entry by id
delete --> delete the entry by id.
if there is another unique element, its better to get it first, extract the id, then call other apis by id only.
list --> list multiple rows with paging.. this can take various filtering arguments with most of them null, as well as support free form search if required.

beyond this, if there is any other action supported by service related to business logic, it generally has a post api corresponding to it. but above mentioned apis
pretty much are applicable in every place.

### Writing mcp tools.
Thing with mcp tools is that we dont want to have one to one mapping for every api. 
It depends on domain knowledge of the feature you are implementing.. 
for apis we can afford to have multiple apis created , even if we dont use it. But for mcp tools, those will live in llm context window, so we should only add those mcp tools which are truly required.

Tool descriptions sit in the model's context on every turn, so every sentence
is paid for on every call. Keep them extremely concise: two or three sentences
saying what the tool does and any rule the agent must follow to use it right.
No examples, no restating the input schema, no desk-level prose — that belongs
in the domain guide. Input `.describe` strings follow the same rule: a phrase,
not a paragraph.
