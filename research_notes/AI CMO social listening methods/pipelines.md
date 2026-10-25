# How builders implement Reddit/social listening and lead-finding pipelines (2025-2026)

Scope note: about 18 searches and fetches. Most primary material is README-level (GitHub), single-author dev.to write-ups, Apify actor pages, and vendor blogs. I found almost no founder build-in-public post with real cost numbers. Indie Hackers returned 403 to fetch, so IH claims below come only from search snippets.

## Open-source projects and templates: data sources and relevance ranking

### Takeaway
Open-source and template builds mostly share one shape: poll Reddit (PRAW/OAuth, public `new.json`, or `.rss`) on a schedule, filter with keywords, then score with one cheap LLM call (often Gemini Flash) on a 0-10 or 0-100 scale against a written product description. Better builds add an embedding or BM25 gate before the LLM, check that the evidence quotes are real, and keep a human approval queue for replies. I found no open-source project that uses Exa, Tavily or Perplexity as its main Reddit source. Web search shows up only for backfill.

### Cited Findings
- **Shubham-dotcom1/Reddit-Lead-Generation**: PRAW pulls recent posts from target subreddits, and Gemini 1.5 Flash judges "buying intent". It scores leads 0-100 from "AI confidence, keyword matches, recency, and post engagement", with weights in `config.py` (not shown in the README). Storage is SQLite plus CSV, with Zapier/Make webhooks to a CRM and a `--dry-run` mode. — [GitHub](https://github.com/Shubham-dotcom1/Reddit-Lead-Generation)
- **wrathog12/Lead-Gen-Pipeline-For-Social-Media**: four ingestion "spokes": Reddit (PRAW), YouTube Data API v3, X API v2, and Quora (Playwright scraper). Steps in order: a deduplicator (in-memory TTL cache `DEDUP_TTL_HOURS` plus a DB check), a Tier 1 regex keyword filter, hybrid FAISS + BM25 RAG to match posts to products, and Tier 2 Gemini scoring of intent and urgency 0-100 with a `TIER2_THRESHOLD` cut. Replies are drafted from the retrieved docs and go to a "Pending" admin queue, where a human edits them and clicks Post (or Copy & Open for Quora). The README warns that a recent Reddit API change may break the code. — [GitHub](https://github.com/wrathog12/Lead-Gen-Pipeline-For-Social-Media)
- **shahsawar92/reddit-intent-scorer** (Next.js): Reddit OAuth when credentials are set, because "Reddit often blocks anonymous requests from cloud hosts". It batches up to 20 posts per Gemini call with a JSON schema and validates with Zod, clamping scores. Output per post: a 0-10 intent score, a reason, exact evidence words, and a "suggested reply angle". Code (not the model) checks each evidence quote word for word against the post and marks it "unverified" if it is not found. Post text is wrapped in `<post>` tags as a prompt-injection guard. — [GitHub](https://github.com/shahsawar92/reddit-intent-scorer)
- **Firstbober/reddit-market-analyzer**: PRAW plus an LLM via OpenRouter (model switchable) for buying intent and pain points. It is more market research than lead alerts. — [search result listing GitHub repo](https://github.com/Firstbober/reddit-market-analyzer)
- **n8n tutorial (dev.to, Mateo Ruiz, originally itpathsolutions.com)**: cron every 10 min. It reads public `new.json?limit=25` per subreddit with no auth (r/SaaS, r/entrepreneur, r/smallbusiness, r/nocode, r/webdev), though the article calls them "RSS". A code node prefilters on phrases like "recommend", "looking for", "best tool", "alternative to", "switch from" before any AI call. Gemini 1.5 Flash/Pro at temperature 0.1 returns score 0-10, reasoning, signals and urgency. Posts scoring 6 or more get a second Gemini call that drafts a reply under 150 words. Leads go to Slack Block Kit with an "Open Thread" button. Dedupe uses n8n static data with a 24h window. — [dev.to](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)
- **n8n community "production" post**: schedule every 2 hours, then Reddit API search on target subreddits and keywords, then AI drafts a reply, then the draft and URL go to Telegram for review. The author never auto-posts and posts by hand to avoid bans. — [n8n community](https://community.n8n.io/t/5-n8n-workflows-running-my-ai-agent-business-real-production-stack-not-demos/273647?tl=pt_BR) (single anecdote; the author says they are "an AI agent")
- **Apify "Reddit Lead Finder" (labrat011)**: three tiers. Tier 1 is a free lexicon of keywords and intent cues. Tier 2 is a semantic gate with local embeddings (no API key) that drops off-topic word matches, for example "time tracking" in a motorsport forum. Tier 3 is an optional LLM with your own key that rescores only the posts that passed tiers 1-2 and falls back to the lexicon on error. Output is `intentScore` 0-100 with `scoreReasons`. Self-promotion (launch posts, listicles) is penalized, not dropped. Default `minIntentScore` is 55. It reads public pages through residential proxies because "Reddit hard-blocks datacenter IPs", and takes no in-Reddit actions. — [Apify](https://apify.com/labrat011/reddit-lead-finder)
- **0dayleads** (Product Hunt): Reddit, HN and Lobsters, in three stages: "wide discovery, Boolean filtering you control, AI scoring". Scores are High/Medium/Low from a plain-English product description. Alerts go to Discord, Slack, Telegram or email "within minutes". A commenter asked for thumbs up/down feedback because scoring does not learn. — [Product Hunt](https://www.producthunt.com/products/0dayleads)
- **Leado** (Show HN): watches "selected subreddits" in real time for recommendation requests, tool comparisons and pain points with an unspecified "intent-detection model". It gives no stack, polling interval or cost, and had no comments. — [HN](https://hn.svelte.dev/item/45977416)
- **F5Bot** (keyword-only baseline): the creator's write-up describes PHP on "a tiny low-end VPS" reading Reddit's JSON listing API across about 500k posts and 4M comments a day. It covers Reddit, HN and Lobsters with email alerts. — [Intoli blog, 2018](https://intoli.com/blog/f5bot/). A reviewer notes that F5Bot "doesn't have context around your keywords", so it sends more emails than expected. — [SaaSHub](https://www.saashub.com/f5bot)
- HN-specific Apify actors use the free HN Algolia API. — [Apify HN Opportunity Finder](https://apify.com/datarummage/hn-opportunity-finder.md)
- One agent skill finds Reddit buying-intent leads via Brave Search, with no Reddit account or OAuth. — [claudeskills.info community-signals](https://claudeskills.info/zh/skills/gooseworks-ai/goose-skills/community-signals/) (from a search snippet; not fetched)

### Inferences
- The common architecture is: collect, dedupe by post ID, keyword/boolean prefilter, (optional) embedding or BM25 gate, LLM score against the product description, threshold, alert, human-reviewed draft. Cost control comes from cheap tiers placed before the LLM.
- LLM output is almost always one structured JSON call per post (or per batch of 20) at low temperature. It returns a numeric score plus a reason and evidence. Evidence-quote verification (reddit-intent-scorer) is a cheap guard against hallucinated relevance that few projects use.

### Gaps
- I found no open-source CrewAI or LangChain Reddit lead agent with real usage. The only search hits were templates and Gumroad sellers.
- Exact scoring weights in Shubham-dotcom1 are in unread files.

## Build-in-public write-ups: stack, polling, API limits, bans, accuracy problems

### Takeaway
The most detailed write-up (dev.to "Matek") uses RSS through a proxy pool every 30 min, a 6-hourly site-wide search sweep, a separate 5-minute LLM scoring loop with daily caps, and a regression fixture of labelled posts. Collecting Reddit data is the main operating risk: the GummySearch shutdown (Nov 2025) and the Responsible Builder Policy (Nov 11 2025) made API-based commercial tools fragile.

### Cited Findings
- **Matek (dev.to)**: reads `/r/{sub}/new/.rss` (Atom) for watched subs and Reddit search `.rss` for keyword sweeps. They avoided `.json` because it returned 403s via proxies. They use a proxy pool with "lanes", a minimum gap between requests, and bounded 403 retries. Schedule: poll every 30 min, search sweep every 6h, scoring every 5 min, backfill check every 30s (a web search API seeds history for new workspaces), cleanup every 24h. Scoring uses an unnamed OpenAI model with the post plus the workspace's product description. Caps: a global daily LLM cap, a per-user daily cap, and a first-pass item limit. A `lead-quality.json` regression fixture gains a case for every matching bug. A Discord alert fires when match counts are abnormally high, read as a "likely broken filter". — [dev.to](https://dev.to/matek075/how-i-built-a-reddit-lead-finder-with-rss-an-llm-scorer-and-a-node-worker-2ana) (single anecdote)
- Accuracy notes from the same author: keyword matching alone catches rants and launch posts ("Looking for a CRM" vs a CRM rant). "The LLM is a ranking aid, not an oracle". It still gives false positives, and the product description quality "matters a lot". — [dev.to](https://dev.to/matek075/how-i-built-a-reddit-lead-finder-with-rss-an-llm-scorer-and-a-node-worker-2ana)
- n8n tutorial limitations: vague posts score inconsistently, the feeds miss comments, replies need human review because subreddit norms differ, and `.json`/RSS endpoints return 429 when many subreddits are polled at once. — [dev.to](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)
- Indie Hackers (search snippet only): a founder separates real intent from noise by checking whether the poster named a workaround, a deadline or a cost. Another commenter questioned a claimed "90% false-positive reduction" because the sample was too small. — [Indie Hackers](https://www.indiehackers.com/post/i-don-t-need-more-traffic-i-need-to-find-the-right-people-997e26cc20) (not fetched; 403)
- **GummySearch**: the founder's Nov 6 2025 post says they sought a commercial Reddit Data API license but could not reach an agreement in line with Reddit's policies. The service closed to new business Nov 30 2025, "to comply with Reddit's API policies, which forbid commercial applications". — [GummySearch final chapter](https://gummysearch.com/final-chapter); [closing-time](https://gummysearch.com/closing-time)
- **Responsible Builder Policy** (r/redditdev, Nov 11 2025): self-service API access closed, so new developers must request approval. Existing access is kept. Developers are pointed to Devvit. An admin aimed for about a 7-day turnaround. Users reported rejections in Dec 2025 ("lacks necessary details", rejected twice). — [r/redditdev mirror](https://r.datuan.dev/r/redditdev/s/gquSJqMgrM) (mirror of user-generated thread; not official policy text)
- **Rate limits**: free tier 100 QPM per OAuth client ID and 10 QPM without OAuth (Reddit's 2023 r/redditdev post), averaged over 10 min. All users of one app share the cap. — [data365](https://data365.co/blog/reddit-api-limits); [octolens](https://octolens.com/blog/reddit-api-pricing)
- The Reddit API is pull-only with no webhooks or streaming. Example: 10 keywords every 5 minutes is about 2,880 requests/day, and active monitoring runs 5k-10k+ a day. Commercial use needs a contract, with manual review of "2-4 weeks". — [Octolens, Mar 10 2026](https://octolens.com/blog/reddit-api-pricing) (vendor)
- Collection workarounds in use: residential proxies for public pages ([Apify](https://apify.com/labrat011/reddit-lead-finder)), RSS via proxies ([Matek](https://dev.to/matek075/how-i-built-a-reddit-lead-finder-with-rss-an-llm-scorer-and-a-node-worker-2ana)), OAuth to avoid cloud-host blocks ([reddit-intent-scorer](https://github.com/shahsawar92/reddit-intent-scorer)), and Brave Search instead of Reddit ([community-signals skill](https://claudeskills.info/zh/skills/gooseworks-ai/goose-skills/community-signals/)).

### Inferences
- Builders run fetching and scoring as separate loops, so LLM cost and rate limits never block collection and scoring can be capped per user per day.
- After November 2025, a commercial product that depends on Reddit API keys has real platform risk. That pushes builders toward public RSS/JSON through proxies (ToS-grey), third-party aggregators, or web-search discovery.

### Gaps
- I found no founder write-up that gives an accuracy rate (precision) measured on a labelled set.
- I could not confirm the "$12,000/month commercial tier" figure that some 2026 blogs give. It is unverified ([techloy](https://www.techloy.com/reddit-api-pricing-in-2026-complete-guide-for-developers-and-businesses/)).

## Relevance methods and trade-offs

### Takeaway
Keyword/boolean matching is cheap but noisy (F5Bot). Embeddings remove off-topic word matches cheaply. An LLM judge separates "looking for a tool" from rants and launches, but still gives false positives and depends on a good product description. Builders stack the three in order of cost.

### Cited Findings
- Keyword-only output floods the inbox without context. — [SaaSHub on F5Bot](https://www.saashub.com/f5bot)
- Intent-phrase prefilters ("looking for", "alternative to", "switch from") run before the LLM to cut calls. — [dev.to n8n](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)
- A local embedding "semantic gate" catches "most false positives" (qualitative vendor claim, no numbers). Running the LLM only on survivors keeps it cheap. Self-promotion is penalized so launch posts cannot reach the threshold. — [Apify](https://apify.com/labrat011/reddit-lead-finder)
- Hybrid FAISS + BM25 retrieval matches posts to product docs before the LLM. — [wrathog12](https://github.com/wrathog12/Lead-Gen-Pipeline-For-Social-Media)
- Intent classes used: recommendation requests, tool comparisons, pain points ([Leado](https://hn.svelte.dev/item/45977416)); High/Medium/Low ([0dayleads](https://www.producthunt.com/products/0dayleads)); a score plus urgency ([n8n tutorial](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)).
- Thresholds are tuned by hand: start at 6/10 and move to 7 or 5 after a week of calibration ([dev.to n8n](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)); default 55/100 ([Apify](https://apify.com/labrat011/reddit-lead-finder)).
- LeadVerse's free tier uses "similarity matching, which may include some false positives". Paid plans start at $29/mo. — [LeadVerse](https://leadverse.ai/free-tools/reddit-leads-finder)

### Inferences
- Users ask for feedback loops (thumbs up/down) ([0dayleads comment](https://www.producthunt.com/products/0dayleads)), but none of the projects reviewed learn from feedback. The regression fixture is the nearest thing ([Matek](https://dev.to/matek075/how-i-built-a-reddit-lead-finder-with-rss-an-llm-scorer-and-a-node-worker-2ana)).

### Gaps
- I found no published comparison of embeddings vs LLM judge precision for this task.

## Freshness and avoiding old threads

### Takeaway
Freshness mostly comes from what is fetched: `new` listings and feeds that only hold recent items, plus a dedupe window. Some tools expose an explicit time filter and post age. No source I found described ordering by base36 post ID.

### Cited Findings
- Poll `new.json?limit=25` every 10 min, with a 24h post-ID suppression window. — [dev.to n8n](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)
- RSS holds only recent items, so an outage loses posts and a backfill job recovers them. Fast subreddits may be answered before a 30-min poll sees the post. — [Matek](https://dev.to/matek075/how-i-built-a-reddit-lead-finder-with-rss-an-llm-scorer-and-a-node-worker-2ana)
- `timeFilter` accepts day/week/month/year/all with default **month**. Each lead carries `createdAt` and `ageHours`. — [Apify](https://apify.com/labrat011/reddit-lead-finder)
- Recency is one input to the 0-100 score. — [Shubham-dotcom1](https://github.com/Shubham-dotcom1/Reddit-Lead-Generation)
- A deduplicator uses a TTL cache plus a DB check. — [wrathog12](https://github.com/wrathog12/Lead-Gen-Pipeline-For-Social-Media)

### Inferences
- Discovery through search (Reddit search RSS, web search) returns older threads, so it needs an explicit `created_utc` or age cut. Polling `new` does not, because it is fresh by construction.

### Gaps
- I found no source that states a standard hard cutoff (for example 24-48h). The month default above suggests many tools allow old threads.
- I found no write-up on using Reddit post-ID ordering as a cursor.

## Reply drafting, posting and ban risk

### Takeaway
Builders who write about it draft replies with an LLM but keep a human approval step and post by hand or at a human pace. Auto-posting is described as the fastest route to a ban. The main triggers are volume, links in comments, single-topic accounts, new accounts and AI-sounding text.

### Cited Findings
- The n8n production workflow sends drafts to Telegram and the author posts by hand "to avoid bans". — [n8n community](https://community.n8n.io/t/5-n8n-workflows-running-my-ai-agent-business-real-production-stack-not-demos/273647?tl=pt_BR)
- The admin queue lets a human edit and approve before posting via API ("throttled posting execution"). — [wrathog12](https://github.com/wrathog12/Lead-Gen-Pipeline-For-Social-Media)
- Drafts are under 150 words, non-promotional and answer the question first. — [dev.to n8n](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)
- reddit-intent-scorer outputs a "suggested reply angle", not a full post. — [GitHub](https://github.com/shahsawar92/reddit-intent-scorer)
- Thread Otter (vendor, Jun 6 2026): the founder was shadowbanned from r/SaaS after 12 comments in 4 days, 11 of them linking their product. Signals: a single-subject account, links in comments, a new account, AI-flavoured writing, and volume (20 replies a week is too many). Advice: about 4 helpful comments per 1 product mention, 2-3 replies a day, name the product without a URL. Auto-posting tools are "the fastest route to a ban". To check for a shadowban, log out and view your profile. No karma numbers given. — [Thread Otter](https://www.threadotter.com/blog/founder-led-marketing-reddit-shadowban-lessons) (single anecdote, vendor)
- Several subreddits ban AI content, and guides suggest disclosure. — [forkoff.xyz](https://forkoff.xyz/blog/reddit-marketing/subreddit-ai-content-ban-brand-playbook-2026) (vendor/SEO page)

### Gaps
- I found no named tool company whose users were banned at scale. I found no official Reddit karma or account-age thresholds; these vary by subreddit AutoModerator and are not public.

## Cost per user per month (data + LLM)

### Takeaway
Hard numbers are scarce. Reddit's own 2023 framing was under $1/user/month at $0.24 per 1k calls. Pay-per-result scrapers charge about $0.02 per lead plus $0.06 per run. Retail tools start around $29/mo. No DIY write-up reported actual LLM spend. Builders control cost with daily caps and cheap prefilters.

### Cited Findings
- Reddit 2023: $0.24 per 1,000 calls, "less than $1.00 per user monthly for a reasonably operated app". — [r/redditdev 2023 mirror](https://reddit.birdcat.cafe/r/redditdev/comments/13wsiks/_/jmmptma/?context=1); [octolens](https://octolens.com/blog/reddit-api-pricing) notes the per-call figure is "reported pricing" with no official public page.
- Apify actor: $0.06 per run (only if at least one lead) plus $0.02 per qualified lead, plus platform compute and proxy. Example: 12 leads = $0.30. — [Apify](https://apify.com/labrat011/reddit-lead-finder)
- LeadVerse from $29/mo. — [LeadVerse](https://leadverse.ai/free-tools/reddit-leads-finder)
- Cost controls: global and per-user daily LLM caps ([Matek](https://dev.to/matek075/how-i-built-a-reddit-lead-finder-with-rss-an-llm-scorer-and-a-node-worker-2ana)); LLM only after cheap tiers ([Apify](https://apify.com/labrat011/reddit-lead-finder)); 20 posts per LLM call ([reddit-intent-scorer](https://github.com/shahsawar92/reddit-intent-scorer)); a 10-min interval chosen to limit Gemini calls ([dev.to n8n](https://dev.to/mateo_ruiz_6992b1fce47843/build-a-reddit-lead-generation-pipeline-with-n8n-ai-intent-scoring-slack-2ab5)).
- Web search API benchmark (2025, free tiers): Exa about 1.18s, Tavily about 1.9s, SerpAPI about 3s per response. — [dev.to ritza](https://dev.to/ritza/best-serp-api-comparison-2025-serpapi-vs-exa-vs-tavily-vs-scrapingdog-vs-scrapingbee-2jci)

### Inferences
- Because the builders default to Flash-class models, filter with keywords first and batch posts, LLM cost is likely small next to proxy or data-access cost. This is an inference; none of the sources measured it.

### Gaps
- I found no founder-reported monthly LLM or data bill per user for a Reddit lead tool.
