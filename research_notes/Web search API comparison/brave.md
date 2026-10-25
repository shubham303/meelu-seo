# Brave Search API (state as of October 2026)

Research date: 2026-10-25. Main sources: Brave's API reference at api-dashboard.search.brave.com, brave.com/search/api, the Brave Search API Terms of Use, Brave's blog post of 2026-02-12, plus third-party comparisons. Anything not confirmed in a primary source is marked **(unverified)** or **(secondary)**.

## Freshness filtering

### Takeaway
The parameter is `freshness`. It accepts `pd`, `pw`, `pm`, `py` or a custom range `YYYY-MM-DDtoYYYY-MM-DD` (example: `2026-09-01to2026-10-25`). It works on Web Search, News Search and LLM Context alike. I found no public reports of accuracy problems. But the filter depends on Brave's own `page_age` date, so it is only as good as Brave's date extraction.

### Cited Findings
- Web Search `freshness` values: `pd` (last 24 hours), `pw` (last 7 days), `pm` (last 31 days), `py` (last year), or a custom range in the form `2022-04-01to2022-07-30`. Default is empty. — [Brave Web Search query docs](https://api-dashboard.search.brave.com/app/documentation/web-search/query); [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- News Search (`GET https://api.search.brave.com/res/v1/news/search`) takes the same values: `pd` (about 1 day), `pw` (1 week), `pm` (31 days), `py` (365 days), or `YYYY-MM-DDtoYYYY-MM-DD`. — [News API reference](https://api-dashboard.search.brave.com/api-reference/news/news_search/get)
- LLM Context (`https://api.search.brave.com/res/v1/llm/context`) also takes `freshness` with default `""` and the same values: `pd`, `pw`, `pm`, `py`, or `YYYY-MM-DDtoYYYY-MM-DD`. — [LLM Context docs](https://api-dashboard.search.brave.com/documentation/services/llm-context)
- A third-party integration (OpenClaw) says Brave needs both a start and an end date for a custom range in llm-context mode. A `date_before` without a `date_after` is rejected. **(secondary)** — [OpenClaw Brave docs](https://docs.openclaw.ai/tools/brave-search.md)
- Targeted searches found no bug reports or developer complaints about `freshness` giving wrong results. — searches on 2026-10-25, no hits

### Inferences
- `freshness` filters on Brave's own date for each page (`page_age`, which is "published or last modified"). A Reddit thread that was edited, or that got new comments and so a new modified date, could pass a `pw` filter even if it was first posted long ago. Test this before you rely on it.
- For "recent conversations" you can send `freshness=pw` or `pm` and then check the date again with `page_age` on your side.

### Gaps
- Brave publishes no accuracy figures for its date extraction or for the freshness filter.
- The docs do not say if results with no known date are kept or dropped when `freshness` is set. (unverified)

## Dates on results (`age`, `page_age`, `page_fetched`)

### Takeaway
Web, news and discussion results carry `age` (human-readable, for example "2 days ago"), `page_age` (the page's published or last-modified date) and `page_fetched` (when Brave last crawled the page). LLM Context gives `sources[url].age` as a 4-slot array. No source says how often these fields are filled for Reddit or forum results.

### Cited Findings
- `age` (string, optional): "A human-readable representation of the web search result's age. For example, `2 days ago`." — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- `page_age` (string, optional): "The page's date, based on its published or last modified date." The reference gives no format. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- `page_fetched` (string, optional): "A date representing when the web page was last fetched." On video results the format is given as `YYYY-MM-DDTHH:MM:SSZ`. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- Discussion results (`discussions.results[]`) carry `title`, `url`, `description`, `page_age`, `page_fetched`, `fetched_content_timestamp`, `profile`, `type` (always `discussion`) and `data` (ForumData). — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- News results carry the same fields: `age` ("2 days ago") and `page_age` with no format given. — [News API reference](https://api-dashboard.search.brave.com/api-reference/news/news_search/get)
- LLM Context: `sources[url].age` is an array with "the page's date in four fixed positions": a full date, `YYYY-MM-DD`, a relative age and an ISO 8601 timestamp. It is empty when no date is known. `fetched_content_timestamp` comes back only when `enable_source_metadata=true`. — [LLM Context docs](https://api-dashboard.search.brave.com/documentation/services/llm-context)

### Inferences
- In practice `page_age` usually looks like an ISO timestamp with no timezone, such as `2026-10-20T14:03:00`. This comes from general developer experience, not from the docs. Parse it leniently. **(unverified)**
- Use `page_age` for filtering and storage. `age` is only display text and is sometimes missing.

### Gaps
- No source says what share of Reddit, X, LinkedIn or forum results have `page_age`. Only a test run against our own queries can answer this.

## Domain control (`site:`, Goggles, include/exclude)

### Takeaway
There are no `include_domains` or `exclude_domains` parameters. Domain control works two ways. One is search operators inside `q` (`site:`, controlled by `operators`). The other is Goggles: rule files that `$boost`, `$downrank` or `$discard` by `site=` or URL pattern. You can pass a Goggle inline as the `goggles` parameter or host it. A bare `$discard` rule turns a Goggle into an allowlist. Goggles work on Web, News and LLM Context.

### Cited Findings
- Search operators go inside `q`, not in separate parameters (for example `filetype:pdf`). — [Web Search query docs](https://api-dashboard.search.brave.com/app/documentation/web-search/query)
- LLM Context has `operators` (default `true`) and `operators_fallback` (default `true`) switches. — [LLM Context docs](https://api-dashboard.search.brave.com/documentation/services/llm-context)
- What Goggles are: "Goggles are a powerful feature that allows you to customize how search results are ranked." They work with the LLM Context, Web Search and News Search APIs. — [Brave Goggles docs](https://api-dashboard.search.brave.com/documentation/resources/goggles)
- Syntax: `$boost`, `$downrank` and `$discard`, with an optional strength `=N` (1-10), for example `$boost=5,site=example.com`. Path patterns and the `*` wildcard work. When rules conflict, `$discard` wins first, then `$boost` beats `$downrank`, then the higher strength wins. — [Brave Goggles docs](https://api-dashboard.search.brave.com/documentation/resources/goggles)
- Inline or hosted: "For simple use cases, you can pass Goggles rules directly in the query parameter". Separate rules with `\n` (`%0A`). Hosted Goggles suit large rule sets and must be registered at search.brave.com/goggles/create. — [Brave Goggles docs](https://api-dashboard.search.brave.com/documentation/resources/goggles)
- Limits: at most 3 `goggles` values per request (hosted, inline or mixed), 2 MB per file, 100,000 instructions per file, 500 characters per instruction. — [Brave Goggles docs](https://api-dashboard.search.brave.com/documentation/resources/goggles); [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get) ("a single Goggle or a list of up to 3 Goggles")
- Allowlist: a generic `$discard` changes the default action, so anything no other rule matches is dropped. Example: `$discard` / `$boost,site=en.wikipedia.org` / `$boost,site=de.wikipedia.org` keeps only those two hosts. — [brave/goggles-quickstart](https://github.com/brave/goggles-quickstart/blob/main/getting-started.md)
- The `goggles` parameter "can be a URL or inline definition. Multiple goggles can be combined." — [Web Search query docs](https://api-dashboard.search.brave.com/app/documentation/web-search/query)
- The `goggles_id` parameter is not in the current query docs. — [Web Search query docs](https://api-dashboard.search.brave.com/app/documentation/web-search/query)

### Inferences
- An inline allowlist Goggle such as `$discard\n$boost,site=reddit.com\n$boost,site=news.ycombinator.com\n$boost,site=linkedin.com` should keep a query to conversation sites without OR-ing `site:` operators inside `q`. Test whether `site=reddit.com` also matches `old.reddit.com` and `www.reddit.com`, because the quickstart describes `site=` as a hostname match.
- For one platform (for example LinkedIn profiles), `site:linkedin.com/in` in `q` is the simplest option. Goggles are the better fit for multi-domain allow or deny lists.

### Gaps
- The docs do not say whether a Goggle `$discard` allowlist cuts recall, for example by filtering after a fixed top-N retrieval or before it.

## Result count, paging, `extra_snippets`, discussions

### Takeaway
Web Search returns at most 20 results per call (`count` 1-20) and pages with `offset` 0-9, so about 200 results at most. News and LLM Context allow `count` up to 50. `extra_snippets=true` adds up to 5 extra excerpts per result. The `discussions` block holds forum results with a structured `data` object (`forum_name`, `num_answers`, `score`, `title`, `question`, `top_comment`).

### Cited Findings
- Web `count`: "The maximum is 20", default 20. The API may return fewer. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- Web `offset`: "The default is 0 and the maximum is 9." It is 0-based. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- `query.more_results_available` (boolean) says whether another page is worth asking for. — [Web Search responses docs](https://api-dashboard.search.brave.com/app/documentation/web-search/responses)
- News `count` 1-50 (default 20) and `offset` 0-9. — [News API reference](https://api-dashboard.search.brave.com/api-reference/news/news_search/get)
- LLM Context `count` 1-50 (default 20). Other settings: `maximum_number_of_urls` 1-50 (default 20), `maximum_number_of_tokens` 1024-32768 (default 8192), `maximum_number_of_snippets` 1-256 (default 50), `maximum_number_of_tokens_per_url` 512-8192 (default 4096), `maximum_number_of_snippets_per_url` 1-100 (default 50), and `context_threshold_mode` (`strict`/`balanced`/`lenient`/`disabled`). `q` is limited to 1-600 characters and 75 words. GET and POST both work. — [LLM Context docs](https://api-dashboard.search.brave.com/documentation/services/llm-context)
- `extra_snippets`: "allow you to get up to 5 additional, alternative excerpts". They return in `web.results[].extra_snippets`. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get); [responses docs](https://api-dashboard.search.brave.com/app/documentation/web-search/responses)
- `discussions.type` is always `search`, and `discussions.results[]` is a list of DiscussionResult (see the date section above). `data` is "The enriched aggregated data for the relevant forum post". ForumData has `forum_name` (string, required), `num_answers` (int), `score` (string), `title`, `question` and `top_comment`. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- `result_filter` takes a comma-separated list of result types. I could not read the list of allowed values in the fetched part of the reference. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- A third-party SEO guide says Brave pulls forum results from sites like Reddit and StackExchange into the page when it judges a query worth a conversation. **(secondary)** — [toponseek Brave SEO guide](https://www.toponseek.com/en/blogs/brave-search-seo-guide/)
- The LLM Context pipeline lists "forum discussions" among the content it extracts. — [Brave blog, 2026-02-12](https://brave.com/blog/most-powerful-search-api-for-ai/); [AlternativeTo](https://alternativeto.net/news/2026/2/brave-updates-its-search-api-with-a-new-llm-context-endpoint-for-ai-and-new-pricing)

### Inferences
- From older docs, `result_filter` values have been `discussions, faq, infobox, news, query, summarizer, videos, web, locations`. Sending `result_filter=web,discussions` should cut the payload. **(unverified for 2026)**
- Each offset page is a separate billed request. A full 10-page sweep of one query costs about $0.05.
- `discussions` appears only when Brave's intent classifier fires, so do not count on it. Read Reddit URLs from `web.results` as well.

### Gaps
- The list of allowed `result_filter` values was not confirmed from the 2026 reference.
- No source confirms which forums feed `discussions` in 2026, or how often Reddit threads appear there.

## Endpoints and which plan includes them

### Takeaway
The current endpoints are Web Search, News, Images, Videos, Places/Local, LLM Context, Summarizer (via `summary` key), Answers (OpenAI-compatible chat), Spellcheck and Autosuggest. Since 2026-02-12 one **Search** plan covers Web, LLM Context, News, Images, Videos and Places. **Answers** is a separate plan.

### Cited Findings
- Base URL `https://api.search.brave.com/res`. Paths: `/v1/web/search`, `/v1/news/search`, `/v1/llm/context`, `/v1/web/rich` (callback for rich results), `/v1/local/pois` and `/v1/local/descriptions` (POI ids expire in about 8 hours and must not be stored). Auth header: `X-Subscription-Token`. — [News API reference](https://api-dashboard.search.brave.com/api-reference/news/news_search/get); [LLM Context docs](https://api-dashboard.search.brave.com/documentation/services/llm-context); [Web Search query docs](https://api-dashboard.search.brave.com/app/documentation/web-search/query)
- The LLM Context endpoint launched 2026-02-12. It returns relevance-scored text, markdown, JSON-LD, tables, code, forum discussions and YouTube captions instead of links, and Brave says it serves more than 22 million answers a day. Brave reports p90 latency under 500 ms. — [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/)
- The Search plan covers "Web, LLM Context, Images, News, Videos, and more". — [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/); also news, video, image and place search per [Parallel's comparison, 2026-10-16](https://parallel.ai/articles/brave-search-api-vs-parallel.md) **(competitor source)**
- Web Search `summary` "enables summary key generation". The response then holds `summarizer.key` to fetch the summary. — [Web Search API reference](https://api-dashboard.search.brave.com/api-reference/web/search/get)
- The Answers plan offers citation-backed grounding, streaming and OpenAI SDK compatibility. — [brave.com/search/api](https://brave.com/search/api/)
- Place Search endpoint added 2026-02-26. — [AlternativeTo](https://alternativeto.net/news/2026/2/brave-updates-its-search-api-with-a-new-llm-context-endpoint-for-ai-and-new-pricing)

### Gaps
- No primary page confirms whether the Summarizer sits under Search or Answers in the 2026 plans.

## Pricing, plans, rate limits, storage and LLM terms

### Takeaway
There is no free tier anymore. Since 2026-02-12 billing is prepaid and metered. **Search** costs **$5 per 1,000 requests** at **50 QPS**. **Answers** costs **$4 per 1,000 plus $5 per million tokens** at **2 QPS**. Each plan includes **$5 of free credit a month**, but only if you attribute Brave publicly. Using results for LLM inference is allowed. **Storing or caching results beyond transient use is forbidden by the ToS**, and so is training or benchmarking models on them. Storage rights need a separate deal (Enterprise or a storage-rights plan) with no public price.

### Cited Findings
- Search: "$5 per 1,000 requests", $5 free credit each month, 50 QPS. Includes Goggles, extra snippets and schema-enriched results. — [brave.com/search/api](https://brave.com/search/api/)
- Answers: "$4 per 1,000 requests, plus $5 per million input/output tokens", $5 free credit each month, 2 QPS. — [brave.com/search/api](https://brave.com/search/api/)
- Spellcheck: $5 per 10,000 requests. Autocomplete: $5 per 10,000 requests. — [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/). Both 100 QPS per [Parallel's comparison](https://parallel.ai/articles/brave-search-api-vs-parallel.md) **(competitor source)**
- Enterprise: custom price, "Full-funnel Zero Data Retention", custom agreements and NDAs, invoicing. — [brave.com/search/api](https://brave.com/search/api/)
- Billing is prepaid credits with no minimums. The hero banner says "Up to $20 in free calls every month" (that is $5 on each of 4 plans) while each plan shows $5. — [brave.com/search/api](https://brave.com/search/api/); [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/)
- The free credit needs attribution: "attribute the Brave Search API in your project's website / about pages". — [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/)
- Only successful requests are billed. — [Parallel comparison](https://parallel.ai/articles/brave-search-api-vs-parallel.md) **(competitor source)**
- Old plans, now retired: Free (May 2023, 2,000 queries a month, 1 QPS); in Aug 2025, Free AI (5,000 a month), Data for Search, Data for AI, and Base AI / Pro AI (from $5 up to $9 per 1,000). The free tier was removed in February 2026 and a credit card is now charged above the credit, with no spending cap shown. **(secondary)** — [Implicator, 2026-06-08](https://www.implicator.ai/brave-drops-free-search-api-tier-puts-all-developers-on-metered-billing.md)
- Costbench says the top tier dropped "from $30 to $5 per 1K" on 2026-05-19. **(secondary, not confirmed. Brave's own February post already shows $5)** — [Costbench](https://costbench.com/changelog/brave-search-api-price-decrease-2026-05/)
- ToS §3(b)(i) forbids users to "store, cache, or create a database of Search Results, in whole or in part", "other than transient storage required for operation of Customer Applications". — [Brave Search API Terms of Service](https://api-dashboard.search.brave.com/terms-of-service)
- ToS §3(b)(xiii) forbids using results "to create, evaluate, train, re-train, fine-tune, benchmark … or otherwise improve artificial intelligence models". §3(a)(ii) allows use "with the Customer Applications". §3(b)(xii) bans redistribution or resale and §3(b)(ii) bans derivative works. §13.3(ii) requires deleting all results when the contract ends. — [Brave ToS](https://api-dashboard.search.brave.com/terms-of-service)
- The ToS was last updated 2026-09-01. Brave keeps "a record of queries for up to 90 days" for billing and troubleshooting, and Enterprise gets zero data retention. **(competitor source)** — [Parallel comparison](https://parallel.ai/articles/brave-search-api-vs-parallel.md)
- Brave's FAQ: you can store results "with a plan that includes storage rights". It does not say which plan. — [brave.com/search/api](https://brave.com/search/api/)
- The Search plan now includes AI inference rights, which the old "Data for Search" plan did not. — [Implicator](https://www.implicator.ai/brave-drops-free-search-api-tier-puts-all-developers-on-metered-billing.md) **(secondary)**
- Attribution text (ToS §4.4): "POWERED BY BRAVE" plus the logo, shown conspicuously. Attribution in the app is described as optional ("may"), but the free credit depends on it. — [Brave ToS](https://api-dashboard.search.brave.com/terms-of-service); [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/)

### Inferences
- **This matters for our design.** Keeping each result's link, title and snippet in our database (a `social_post`-style table) is more than "transient storage". It likely breaks §3(b)(i) unless we sign a storage-rights or Enterprise deal. The same goes for any `provider_cache` of the raw JSON with a TTL beyond what one request needs. Ask Brave sales in writing before we build on it.
- At $5 per 1,000, 50 QPS is plenty for a server-side collect job. Answers' 2 QPS is too low for fan-out.

### Gaps
- There is no public price or written terms for storage rights in 2026.
- The ToS does not say whether "transient" allows a short cache, such as the 6-hour per-keyword cursor we use.
- No source says whether there is a monthly cap beyond the prepaid balance.

## Index, and Reddit coverage and freshness

### Takeaway
Brave runs its own crawler and index (it claims more than 40B pages and over 100M updates a day). It does not resell Google or Bing. Reddit has blocked all crawlers except Google's in robots.txt since July 2024, and Brave's crawler skips anything Googlebot cannot crawl. So Brave's fresh Reddit coverage is likely weak. I found no 2025-2026 primary statement from Brave about Reddit crawling or a Reddit licensing deal.

### Cited Findings
- Index claims: "Over 40 billion pages, over 100 million updates a day" on Brave's API page. Brave's security docs say 20B+ pages are indexed out of 100B known URLs. — [Parallel comparison](https://parallel.ai/articles/brave-search-api-vs-parallel.md) **(competitor quoting Brave)**
- Reddit changed robots.txt on 2024-07-01 to block most crawlers except Google. Microsoft confirmed Bing was blocked. — [Search Engine Land](https://searchengineland.com/microsoft-confirms-reddit-blocked-bing-search-444385); [Gigazine, 2024-07-25](https://www.gigazine.net/gsc_news/en/20240725-reddit-block-without-google)
- Brave's crawler uses no distinct user agent, and "if a domain or page is not crawlable by Googlebot, Brave Search's bot will not crawl it either". — [toponseek](https://www.toponseek.com/en/blogs/brave-search-seo-guide/); [WebmasterWorld](https://www.webmasterworld.com/search_engine_spiders/5060231.htm) **(secondary)**
- Users report that Brave shows some Reddit results, but far fewer than Google, and that new Reddit results come only through Google-backed engines. **(user forum, 2024, unverified)** — [Techlore discussion](https://discuss.techlore.tech/t/google-is-the-only-search-engine-that-works-on-reddit-now-thanks-to-ai-deal/9332)

### Inferences
- Reddit's robots.txt disallows everyone but Google, and Brave obeys Google-equivalent rules. So Brave probably cannot crawl new Reddit threads directly. Any Reddit URLs it has may come from older crawls or link discovery, without fresh content. Test this: run `site:reddit.com` with `freshness=pw` on a few keywords and count the hits.
- X, LinkedIn and Facebook mostly block crawlers or require login, so expect thin, mostly profile-level coverage. LinkedIn `/in/` profiles are partly public and may index better.

### Gaps
- There is no 2025-2026 measurement of Brave's Reddit, X, LinkedIn or Facebook coverage or freshness.
- I found no Brave statement about a Reddit license.

## Independent evidence of quality

### Takeaway
On general agent-search benchmarks Brave sits in the top group, level with Exa, Parallel and Firecrawl and ahead of Tavily, and it is one of the fastest. None of these benchmarks tests recent social or forum content.

### Cited Findings
- AIMultiple agentic search benchmark (December 2025 snapshot, page updated 2026-05-13; 100 queries, 8 APIs, GPT-5.2 judge, 10% human check): Brave Agent Score **14.89** (CI 13.80-15.93), Firecrawl 14.58, Exa 14.39, Parallel Pro 14.21, Tavily 13.67, Parallel Base 13.50, Perplexity 12.96, SerpAPI 12.28. The top four are statistically tied; only Brave over Tavily was significant. Brave had the lowest latency at **669 ms** (Tavily 998 ms, Exa about 1.2 s). — [AIMultiple](https://aimultiple.com/agentic-search)
- Artificial Analysis Search Index (2026-09-28): Brave LLM Context **75**, tied with Parallel advanced (DeepSearchQA F1 78, BrowseComp 77, AA-Omniscience 69), behind Perplexity Search medium (80) and Octen (77). 22.0 s per task against Parallel's 40.7 s. **(as reported by competitor Parallel)** — [Parallel comparison](https://parallel.ai/articles/brave-search-api-vs-parallel.md); [Parallel article](https://parallel.ai/articles/the-honest-2026-comparison-web-search-apis-for-ai-agents)
- Openbenchmarks (September-October 2026, published by Parallel): coding-agent retrieval 38.0% (Brave LLM Context) against 66.7% (Parallel Fast). Company-news lookup 94.0% (Brave) against 93.3% (Parallel Basic). Multi-hop company search F1 28.0. **(competitor source)** — [Parallel comparison](https://parallel.ai/articles/brave-search-api-vs-parallel.md)
- Vendor claims: Ask Brave (LLM Context + Qwen3) scored 4.66 out of 5 against Google AI Mode 4.39, ChatGPT 4.32 and Perplexity 4.01 (2025-11-30, 1,500 queries, LLM judges). The June 2026 Elo rerun gave Ask Brave 1169 and Grok 1157. Answers is reported at 94.1% F1 on SimpleQA. **(vendor-reported)** — [Brave blog](https://brave.com/blog/most-powerful-search-api-for-ai/)

### Inferences
- Brave is a strong, cheap and fast choice for general queries. For our use case (fresh Reddit, X and LinkedIn threads), general benchmarks tell us little. Our own probe on 20-50 real keywords, measuring hit rate, `page_age` coverage and date accuracy, should decide.

### Gaps
- No independent benchmark of freshness or social and forum recall for Brave or its rivals.
- I could not reach Artificial Analysis's own page (404 at artificialanalysis.ai/search), so its numbers come from Parallel's write-up.
