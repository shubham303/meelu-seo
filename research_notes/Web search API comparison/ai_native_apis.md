# AI-native web search APIs (state as of 2026-10-25): date filtering, domains, price, terms, Reddit and LinkedIn coverage

Scope: Parallel Search API, Exa, Tavily, Perplexity Search API, DeepSeek Search API, You.com Search API, Jina (s.jina.ai / DeepSearch), Firecrawl search. All pages were fetched on 2026-10-25 unless noted. "Not stated" means the official page fetched did not say it.

## 1. Date and freshness filters: parameter names, where they go, granularity, custom ranges

### Takeaway
Every provider except Jina has a documented date filter, but they differ a lot. Only Parallel is "after only" (`after_date`, no before). Exa, Tavily, Perplexity, DeepSeek, You.com and Firecrawl all support custom from/to ranges. Perplexity and Firecrawl are the only ones with an "hour" window. Tavily is the only one with an explicit strict switch that drops undated results (`filter_by_published_date`).

### Cited Findings
**Parallel (POST `/v1/search`)**
- Date filter is `advanced_settings.source_policy.after_date`, a string in `YYYY-MM-DD`; "Limits results to content published on or after this date." No `before_date` field exists in the request schema. — [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)
- There is also `advanced_settings.fetch_policy.max_age_seconds` (minimum 600), which controls how old a cached page copy may be, not publish date. — [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)

**Exa (POST `/search`)**
- `startPublishedDate` / `endPublishedDate` take ISO 8601 date-times (top level of the body). — [Exa search reference](https://exa.ai/docs/reference/search)
- `startCrawlDate` / `endCrawlDate` are now "deprecated and ignored"; sending them returns an `IGNORED_FIELD` warning. (The task brief listed `startCrawlDate` as current; it is not.) — [Exa search reference](https://exa.ai/docs/reference/search)
- Content freshness is separate: `contents.maxAgeHours` (-1 to 720; 0 = fetch fresh, -1 = cache only). `livecrawl` is deprecated. — [Exa search reference](https://exa.ai/docs/reference/search)
- The `company` and `people` categories do not support `startPublishedDate`/`endPublishedDate` (400 error). The `lite` type rejects any parameter outside a limited set, and does not support freshness options that need live fetching. — [Exa search reference](https://exa.ai/docs/reference/search)

**Tavily (POST `/search`)**
- `time_range`: `day`, `week`, `month`, `year` (or `d`, `w`, `m`, `y`). `start_date` / `end_date`: `YYYY-MM-DD`. — [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- `filter_by_published_date` (default false) "Removes results outside the date window, including results with no detectable date." — [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- The current spec has no `days` parameter (the brief listed it; it is an older parameter and is not in the 2026 spec). — [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- The best-practices page does not explain how `time_range` and `start_date` interact; examples use one or the other. — [Tavily search best practices](https://docs.tavily.com/documentation/best-practices/best-practices-search)

**Perplexity Search API (POST `/search`)**
- `search_recency_filter`: `hour`, `day`, `week`, `month`, `year`. — [Perplexity Search reference](https://docs.perplexity.ai/api-reference/search-post)
- `search_after_date_filter`, `search_before_date_filter` (publish date) and `last_updated_after_filter`, `last_updated_before_filter` (last-modified date). Input format is `MM/DD/YYYY`; output dates are `YYYY-MM-DD`. — [Perplexity Search reference](https://docs.perplexity.ai/api-reference/search-post)

**DeepSeek Search API (POST `https://api.deepseek.com/v1/tools/search`)**
- No date parameter. Dates are query operators inside `query`: `after:` and `before:`, with year (`after:2025`) or full-date (`after:2025-01-01`) granularity. — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)
- The query is limited to 1-128 Unicode characters including operators. — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)

**You.com (POST `/v1/search`)**
- `freshness`: `day`, `week`, `month`, `year`, or a custom range `YYYY-MM-DDtoYYYY-MM-DD`. "If the query has a temporal keyword and `freshness` is also set, the broader timeframe is used." — [You.com Search reference](https://you.com/docs/api-reference/search/v1-search)

**Firecrawl (POST `/search`)**
- `tbs` (Google-style): `qdr:h`, `qdr:d`, `qdr:w`, `qdr:m`, `qdr:y`; custom range `cdr:1,cd_min:MM/DD/YYYY,cd_max:MM/DD/YYYY`; sort by date `sbd:1`; combinable (e.g. `sbd:1,qdr:w`). — [Firecrawl search reference](https://docs.firecrawl.dev/api-reference/endpoint/search)

**Jina (s.jina.ai)**
- The official Reader page describes s.jina.ai only as "prepend `https://s.jina.ai/?q=` to your query" and returns top five results; it documents no date filter. — [Jina Reader](https://jina.ai/reader)
- Third-party MCP wrappers pass a Google-style `tbs` (`qdr:h` ... `qdr:y`) and `num` (1-100) to Jina search. Secondhand, not confirmed by Jina docs. — [jina-mcp tools source (third-party)](https://glama.ai/mcp/servers/@wlmwwx/jina-mcp/blob/c20162462548ac8b8995b619d9a45a9d26a681b9/src/tools/jina-tools.ts); [Jina MCP Tools (third-party)](https://mcpservers.org/ja/servers/PsychArch/jina-mcp-tools)

### Inferences
- For a "last N days" job, Tavily (`start_date` + `filter_by_published_date: true`) and Perplexity (`search_after_date_filter`) give the most explicit control. Parallel's `after_date` is enough for "since the last run" cursors, because the job never needs an upper bound.
- Firecrawl's `tbs` and Jina's `tbs` look like a pass-through to a Google-like SERP backend, so date behaviour there is likely Google's date logic, not the vendor's own index. This is not confirmed by either vendor.
- DeepSeek's 128-character query cap includes the operators, so `site:reddit.com OR site:news.ycombinator.com after:2026-10-18 "<keyword>"` eats much of the budget.

### Gaps
- No vendor documents whether its date filter uses the original publish date or the last-modified date for forum threads with new comments (Tavily says its date "may be later than the original publish date"; see section 2).
- Jina's official s.jina.ai parameter list (including any date filter) could not be fetched: `https://s.jina.ai/docs` returned only a page title.

## 2. Published date on results: field name and reliability

### Takeaway
All except Firecrawl web results return some date field, but every vendor calls it an estimate or allows null. Tavily only returns it when asked (`include_published_date`, beta). Do not trust any of them alone for strict recency; check the date inside the page text where it matters.

### Cited Findings
- Parallel: `publish_date`, string or null, `YYYY-MM-DD`. — [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)
- Exa: `publishedDate`, described as an estimate parsed from HTML, `YYYY-MM-DD`. — [Exa search reference](https://exa.ai/docs/reference/search)
- Tavily: `published_date`, returned only when `include_published_date: true` (auto-on for `topic: news`), labelled beta. It is "Tavily's best estimate of when the source was published or last updated. It may be later than the original publish date," and null when no date is found. — [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- Perplexity: `date` (publication, nullable) and `last_updated` (nullable), `YYYY-MM-DD`. — [Perplexity Search reference](https://docs.perplexity.ai/api-reference/search-post)
- DeepSeek: `date`, "The publication time in UTC, formatted as RFC 3339, or `null` when unknown." — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)
- You.com: `page_age` on web and news results; for news it is the "UTC timestamp of the article's publication date." No separate published-date field on web results. — [You.com Search reference](https://you.com/docs/api-reference/search/v1-search)
- Firecrawl: `news` items carry `date`; `web` items list no date field. — [Firecrawl search reference](https://docs.firecrawl.dev/api-reference/endpoint/search)
- Jina: no response date field documented on the official page. — [Jina Reader](https://jina.ai/reader)

### Inferences
- Perplexity's split between `date` and `last_updated` is the most useful for forum threads, where an old thread with fresh replies shows a new last-modified date.
- Firecrawl web results would need a scrape (`scrapeOptions`) or our own date parsing to know the age of a thread.

### Gaps
- No vendor publishes accuracy numbers for its date field. Reliability can only be measured by our own test.

## 3. Domain include/exclude, `site:` and path support (e.g. linkedin.com/in)

### Takeaway
Parallel, Exa and Perplexity document path prefixes in domain filters; Tavily shows `linkedin.com/in` in an example. Firecrawl domain filters are hostname-only (use `site:`/`inurl:` in the query instead). DeepSeek has no domain parameter, only `site:` operators. You.com has big lists but path support is not stated.

### Cited Findings
- Parallel: `advanced_settings.source_policy.include_domains` / `exclude_domains` accept "Plain domains, domain/path prefixes, or bare extensions (e.g., `.gov`)". If `include_domains` is non-empty, `exclude_domains` is ignored. Combined entries max 200. — [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)
- Exa: `includeDomains` / `excludeDomains`, up to 1200 entries each; hostname, hostname plus path prefix (`example.com/docs`), or wildcard subdomain (`*.example.com`). The `people` category does not support `excludeDomains`. — [Exa search reference](https://exa.ai/docs/reference/search)
- Tavily: `include_domains` (max 300), `exclude_domains` (max 150), `include_domains_mode`: `restrict` (default, hard filter) or `prefer`. The spec does not say whether paths are allowed. — [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- Tavily's best-practices page shows `"include_domains": ["linkedin.com/in"]` with the comment "Restrict to LinkedIn profiles". `site:` is not mentioned. — [Tavily search best practices](https://docs.tavily.com/documentation/best-practices/best-practices-search)
- Perplexity: `search_domain_filter`, max 20 entries; prefix `-` for deny (example `"-reddit.com"`); allow and deny cannot be mixed in one request; "append a path to restrict results to a section of a site" (example `nature.com/articles`). — [Perplexity search guide](https://docs.perplexity.ai/guides/search-guide); [Perplexity Search reference](https://docs.perplexity.ai/api-reference/search-post)
- DeepSeek: query operators `site:` (multiple joined with `OR`), `-site:`, `-term`, `"..."`, `-"..."`, `lang:`. No domain parameter. Unknown body fields are ignored. — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)
- You.com: `include_domains` (strict allowlist, up to 500, cannot combine with `exclude_domains` or `boost_domains`), `exclude_domains` (up to 5000), `boost_domains`; `site:` in query, enforced exactly only with `strict_operators: true`, otherwise relaxed when nothing matches. — [You.com Search reference](https://you.com/docs/api-reference/search/v1-search)
- Firecrawl: `includeDomains` / `excludeDomains` are "hostnames only, no protocol or path" and mutually exclusive; query supports `site:`, `-`, `filetype:`, `inurl:`, `intitle:`, `related:`. — [Firecrawl search reference](https://docs.firecrawl.dev/api-reference/endpoint/search)
- Jina: no official domain parameter found; a third-party wrapper exposes `siteFilter`. No `X-Site` header confirmed for search. — [Jina MCP Tools (third-party)](https://mcpservers.org/ja/servers/PsychArch/jina-mcp-tools)

### Inferences
- For LinkedIn profiles: Parallel (`include_domains: ["linkedin.com/in"]`) and Exa (`includeDomains: ["linkedin.com/in"]` or the `people` category) are documented; Tavily is shown by example; Firecrawl would need `site:linkedin.com/in` or `inurl:in` in the query; DeepSeek `site:linkedin.com` plus words.
- You.com's default operator relaxation means a `site:reddit.com` query can silently return non-Reddit results unless `strict_operators: true` is set.

### Gaps
- Whether Tavily and You.com accept path entries in general (beyond Tavily's one example) is not stated.
- Whether DeepSeek's `site:` accepts a path (`site:linkedin.com/in`) is not stated.

## 4. Result count, content/excerpts, search modes, and how they change price and latency

### Takeaway
Default is 10 results everywhere except Jina (5). Max per request: Exa 100, Firecrawl 100, You.com 100 (50 with highlights), Perplexity 20 (50 for `people`), DeepSeek 50, Tavily 20. Fast modes are 1/5 the price at Parallel ($1 vs $5 per 1k) and Perplexity ($1 vs $5 per 1k).

### Cited Findings
- Parallel: `advanced_settings.max_results` default 10; `mode`: `turbo`, `fast`, `basic`, `advanced` (default `advanced`); excerpts always on, markdown, sized by `max_chars_total` and `excerpt_settings.max_chars_per_result`; `objective` (natural-language goal) plus `search_queries` (required, 2-3 recommended). — [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)
- Parallel latency per mode: Turbo ~200ms, Fast ~700ms, Basic ~1s, Advanced ~3s. — [Parallel pricing](https://parallel.ai/pricing)
- Exa: `numResults` 1-100, default 10 ("Limits vary by search type. Higher limits require contacting sales"); `type`: `auto` (default), `lite`, `deep-lite`, `deep`; legacy `instant`/`fast` are replaced by `lite`, and `deep-reasoning` by `deep`. Contents: `text`, `highlights`, `summary`; `additionalQueries` (deep only); `outputSchema` adds about 2s. — [Exa search reference](https://exa.ai/docs/reference/search)
- Tavily: `max_results` 0-20 (default 10); `search_depth`: `basic` (default), `advanced`, `fast`, `ultra-fast`; `chunks_per_source` 1-3 (about 500 chars for basic/fast, 800 for advanced); `ultra-fast` returns one summary per URL; `include_raw_content` (`markdown` or `text`); `auto_parameters` can silently raise depth to advanced (2 credits). — [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- Perplexity: `max_results` 1-50 (above 20 needs `search_type: "people"`); `search_type`: `web` (default), `fast`, `people`; `max_tokens`, `max_tokens_per_page`; returns `snippet`. Up to 5 queries per request, billed as one request but counted as 5 for rate limits. — [Perplexity Search reference](https://docs.perplexity.ai/api-reference/search-post); [Perplexity search guide](https://docs.perplexity.ai/guides/search-guide)
- DeepSeek: `count` 1-50 (default 10); `need_content` (default false); `ori_question` to help query understanding; returns `snippet`, `summary`, `content`, `rerank_score`, `authority`, `site_name`. No modes. — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)
- You.com: `count` 1-100 per section (above 50 with `extraction_mode: "highlights"` returns 422); `offset` 0-9; `extraction` replaces deprecated `livecrawl`; returns `snippets`, `contents`. — [You.com Search reference](https://you.com/docs/api-reference/search/v1-search)
- Firecrawl: `limit` 1-100 (default 10); `sources`: `web`, `news`, `images`; `categories`: `research`, `pdf`, `developer`, `gov`; without `scrapeOptions.formats` results have only URL, title, description. — [Firecrawl search reference](https://docs.firecrawl.dev/api-reference/endpoint/search)
- Jina: returns "the top five results with their URLs and contents"; average latency 2.5s. — [Jina Reader](https://jina.ai/reader)
- Jina DeepSearch: the official Jina MCP removed its deep-search tool in v1.10.0, telling users to run `search_web` then `read_url`. — [jina-ai/MCP](https://github.com/jina-ai/MCP)

### Inferences
- For a collector that just needs URL + title + snippet + date, the cheap modes (Parallel `fast`/`turbo`, Perplexity `fast`, Exa `lite`, Tavily `basic`/`fast`) are the right fit. Snippets are what we store anyway.
- Exa `lite` rejects unknown parameters, so a date or domain filter with `lite` must be tested before relying on it.

### Gaps
- Jina's official DeepSearch API status in 2026 could not be confirmed (only that the MCP tool was removed).
- Perplexity `fast` and `people` latency figures are not published.

## 5. Price per search in 2026, free tiers, rate limits

### Takeaway
Cheapest per 1,000 searches: DeepSeek $0.75, Parallel turbo/fast $1, Perplexity fast $1, Firecrawl about $1.6-2 on paid plans (2 credits per 10 results). Mid: Exa lite $4 / auto $7, Parallel basic/advanced $5, Perplexity web $5, You.com $5, Tavily basic $5-8. Most generous free tier: Parallel (5,000 requests per month).

### Cited Findings
- Parallel (per 1k requests, 10 results): Turbo $1, Fast $1, Basic $5, Advanced $5; $1 per 1k additional results; "Run up to 5,000 requests per month for free"; also "$5 in free credits per month" and "Earn up to $80 at signup"; rate limit 600 requests per minute. — [Parallel pricing](https://parallel.ai/pricing)
- Exa (per 1k requests, up to 10 results): `instant` $4, `lite` $4, `fast` $7, `auto` $7, `deep-lite` $12, `deep` $12, `deep-reasoning` $15; $1 per 1k results above 10; contents $1 per 1k pages per content type (text, highlights, summary billed separately); $10 free credits that reset monthly; QPS not stated. — [Exa pricing](https://exa.ai/pricing)
- Note conflict: the Exa pricing page still lists `fast` at $7 while the API reference says `fast` is legacy and replaced by `lite` ($4). — [Exa pricing](https://exa.ai/pricing); [Exa search reference](https://exa.ai/docs/reference/search)
- Tavily: basic/fast/ultra-fast = 1 credit, advanced = 2 credits. Pay-as-you-go $0.008 per credit ($8 per 1k basic searches); plans: Project $30/4,000 credits, Bootstrap $100/15,000, Startup $220/38,000, Growth $500/100,000 ($0.005 per credit, $5 per 1k basic). 1,000 free credits per month. Rate limits not on that page. — [Tavily API credits](https://docs.tavily.com/documentation/api-credits); [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- Perplexity Search API: $5 per 1k requests (web), $1 per 1k (`search_type: "fast"`). People-search price for the Search API is not listed. Free tier not mentioned. Rejected, rate-limited and failed requests are not billed. — [Perplexity pricing](https://docs.perplexity.ai/getting-started/pricing)
- DeepSeek: $0.75 per 1k successful requests; billed only on HTTP 200 with non-empty `results`. Server-side calls from DeepSeek Harness, Claude Code or Codex are free until per-request billing starts 00:00 Beijing time on 2026-11-01. 100 QPS per account for Search (separate from Fetch, 25 QPS). — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)
- You.com: $5 per 1k calls, "Each request is one billable call, whatever it returns"; "$10 free credit = 2,000 searches"; 100 free queries per day through the MCP server without a key. Default rate limits not captured. — [You.com pricing](https://you.com/pricing)
- Firecrawl: search = 2 credits per 10 results (search with scraping billed at scrape rate, 1 credit per page). Plans: Free 1,000 credits (500 searches), Hobby $19/5,000, Standard $99/100,000, Growth $399/500,000, Scale $749/1,000,000. Search rate limits (requests per minute): Free 10, Hobby 100, Standard 500, Growth 5,000, Scale 10,000. — [Firecrawl pricing](https://www.firecrawl.dev/pricing)
- Jina: each s.jina.ai request costs "a fixed number of tokens, starting from 10,000 tokens"; 10M free tokens per new key; no key is blocked; 100 RPM free/paid, 1,000 RPM premium. Price per token not on the page. — [Jina Reader](https://jina.ai/reader)

### Inferences
- Firecrawl per-1k cost derived: Standard $99/100,000 credits = $0.00099/credit, times 2 = about $1.98 per 1k searches (10 results); Scale about $1.50. Hobby about $7.60.
- Jina free tier: 10M tokens / 10,000 per search = about 1,000 free searches per key.
- If the product pays the vendor's reported cost per call, Exa's `costDollars` and Parallel's `usage` SKU arrays in the response make metering easy. — [Exa search reference](https://exa.ai/docs/reference/search); [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)

### Gaps
- Default rate limits for Exa, Perplexity, Tavily and You.com were not found on the pages fetched.
- Jina per-token price could not be confirmed.

## 6. Terms: storing and caching results, use with LLMs

### Takeaway
Parallel and Exa terms both restrict copying or caching outputs; Parallel says outputs "shall not be copied, cached, stored, or made available to other End Customers". This conflicts with a shared, cross-user cache of raw vendor responses. Tavily's terms are silent on caching but limit use to internal business purposes. DeepSeek's guide has no caching terms. Using results as LLM context is the intended use everywhere; using them to train competing models is barred (Parallel, Tavily, Exa).

### Cited Findings
- Parallel Sec. 2(b): outputs from a query are meant mainly for one End Customer and "shall not be copied, cached, stored, or made available to other End Customers or other third parties"; customers may incorporate outputs "into materials that Customer provides to its End Customers". — [Parallel customer terms](https://parallel.ai/customer-terms)
- Parallel Sec. 2(c)(xi): no "making available Customer Outputs from previous queries for future uses"; Sec. 2(c)(vi): no using outputs to "create synthetic training data to develop or train a language model"; Sec. 4(b): Parallel may use Customer IP to train its models. — [Parallel customer terms](https://parallel.ai/customer-terms)
- Exa ToS 4.2(a): you may not "download, modify, copy, distribute, transmit, display, perform, reproduce, duplicate, publish, license, create derivative works from, or offer for sale any information contained on, or obtained from or through, the Services, except for temporary files that are automatically cached by your web browser for display purposes, or as otherwise expressly permitted in these Terms or by us in writing". Exa may also use User Input and Output to improve its services, and bars using Output to develop a competing product. — [Exa terms (PDF)](https://exa.ai/terms)
- Tavily: no clause on caching search results; use limited to "Customer's internal business purposes"; no resale or redistribution of "the Services"; Sec. 1.7 says Services "does not include Output"; Sec. 6.6 bars using AI Functionality output to develop competing models; Tavily and its AI providers may retain inputs and outputs. — [Tavily terms](https://www.tavily.com/terms)
- DeepSeek search guide contains no caching or storage terms. — [DeepSeek search guide](https://api-docs.deepseek.com/guides/search)

### Inferences
- A cache keyed by query fingerprint that serves one user's Parallel or Exa response to another user looks like it breaks Parallel 2(b)/2(c)(xi) and possibly Exa 4.2(a), unless a written agreement says otherwise. Storing only the link, title and snippet that a user's job chose to keep is closer to "materials provided to End Customers", but this is a legal reading, not a confirmed one.

### Gaps
- Perplexity, You.com, Firecrawl and Jina terms were not fetched in this pass (tool-call budget). Their caching rules are unverified.
- Exa's terms were read from a PDF; whether Exa's API-specific terms (if separate) relax 4.2(a) for API customers was not confirmed.

## 7. Reddit coverage: indexed, recent threads, and why Exa returns none

### Takeaway
Exa refuses Reddit as a source (independent test on 2026-10-13/14 got `SOURCE_NOT_AVAILABLE`), which matches our own zero-result test. The likely reason is Reddit's crawler block since June 2024 (only Google allowed) and its 2025 lawsuits against scrapers, but Exa does not say so publicly. No vendor documents Reddit coverage; Reddit shows up in vendor docs only as an exclude example. Each provider must be tested directly.

### Cited Findings
- An Exa review says "Exa refuses some domains outright (SOURCE_NOT_AVAILABLE for Reddit and Instagram)"; a subreddit listing was blocked in both cached and live-crawl modes; blocked fetches returned HTTP 200 and cost nothing, so check the per-URL `statuses` array. Tests run 2026-10-13/14, article dated 2026-10-22. The article does not say why. — [GoLogin Exa review](https://gologin.com/blog/exa-ai-review)
- Reddit changed robots.txt in June 2024 so that "Google has become the exclusive search engine capable of surfacing results from Reddit"; Bing, DuckDuckGo, Mojeek and Qwant returned no Reddit results; linked to a $60M Google-Reddit AI deal. (2024 report; current robots.txt could not be fetched, reddit.com blocked the fetch.) — [AlternativeTo, July 2024](https://alternativeto.net/news/2024/7/reddit-now-blocking-search-engines-and-ai-bots-from-showing-its-results-except-for-google)
- A secondary source says Reddit sued SerpApi, Oxylabs, AWMProxy and Perplexity in October 2025 and that on 2026-07-31 the court largely denied motions to dismiss, letting DMCA claims against SerpApi and Perplexity proceed (pleading stage only). Not verified against the court record. — reported via search summary; sources listed: [Yahoo News](https://www.yahoo.com/news/articles/reddit-blocking-wayback-machine-archiving-071749018.html), [PhoneArena](https://phonearena.com/news/reddit-reportedly-blocking-data-scraping-search-crawlers_id151896)
- Perplexity's own search guide uses `"-reddit.com"` as a denylist example ("Exclude social media sites"), and says nothing about Reddit coverage. — [Perplexity search guide](https://docs.perplexity.ai/guides/search-guide)
- Parallel examples (LangChain) show `exclude_domains: ["reddit.com", "twitter.com"]`; no example with Reddit in `include_domains` was found. — [LangChain Parallel search](https://docs.langchain.com/oss/python/integrations/tools/parallel_search)
- Searches found no 2026 report of Reddit specifically blocking Parallel, Tavily, You.com or Firecrawl. — (negative result; no source)

### Inferences
- Vendors that proxy a Google-like SERP (Firecrawl `tbs`, Jina `tbs`, possibly You.com and DeepSeek) are the most likely to return Reddit URLs, because Google is still allowed to index Reddit. Vendors with their own crawled index (Exa, likely Parallel) are the most likely to have gaps, since Reddit's robots.txt blocks their crawlers. Not confirmed by any vendor.
- Perplexity being a named Reddit defendant raises the risk that its index treats Reddit cautiously, but nothing found says it excludes Reddit.
- Since we store only link, title and snippet, a SERP-style vendor with `site:reddit.com` plus a date filter is enough; we do not need the vendor to fetch Reddit page content.

### Gaps
- No provider documents whether reddit.com is in its index or how fresh it is. A live test per provider (`site:reddit.com` or domain filter, last 7 days) is the only way to answer.
- Same open question for x.com, linkedin.com/posts and facebook.com; nothing found in this pass.

## 8. LinkedIn-profile-specific features

### Takeaway
Two vendors have a people mode: Exa's `people` category (replaced `linkedin` in December 2025, 1B+ profiles, weekly refresh, no date filters, no `excludeDomains`) and Perplexity's `search_type: "people"` (only documented as allowing up to 50 results). Others rely on a `linkedin.com/in` domain or path filter.

### Cited Findings
- Exa `category` values: `company`, `publication`, `news`, `personal site`, `financial report`, `people`; `linkedin profile` and `tweet` are no longer listed. — [Exa search reference](https://exa.ai/docs/reference/search)
- Exa changelog: replacing the `linkedin` category with `people` "to provide better, more comprehensive people search results" (December 2025). Index of "1B+ public professional profiles aggregated from LinkedIn, company pages, and other sources", refreshed weekly. — [Exa changelog](https://docs.exa.ai/changelog); [Exa people for coding agents](https://exa.ai/docs/reference/verticals/people-for-coding-agents.md)
- `people` rejects `startPublishedDate`/`endPublishedDate` and `excludeDomains` with a 400. — [Exa search reference](https://exa.ai/docs/reference/search)
- Competitor critique: precision drops on complex queries because Exa maps natural language onto unstructured web content (vendor claim by Crustdata, not independent). — [Crustdata](https://crustdata.com/blog/why-exa-doesnt-work-for-structured-people-search)
- Perplexity Search API: `search_type: "people"`; `max_results` above 20 requires it. What it returns (LinkedIn or not) is not documented on the guide page. — [Perplexity Search reference](https://docs.perplexity.ai/api-reference/search-post); [Perplexity search guide](https://docs.perplexity.ai/guides/search-guide)
- Tavily: `include_domains: ["linkedin.com/in"]` example "Restrict to LinkedIn profiles". — [Tavily search best practices](https://docs.tavily.com/documentation/best-practices/best-practices-search)
- Parallel: path prefixes allowed in `include_domains`, so `linkedin.com/in` is a valid entry by the spec. — [Parallel Search API reference](https://docs.parallel.ai/api-reference/search-beta/search)

### Inferences
- Exa `people` cannot be combined with a recency filter, which is fine for profiles (profiles are not "recent conversations").
- Perplexity `people` pricing for the Search API is unlisted; the only $5/1k figure is for the Agent API tool. — [Perplexity pricing](https://docs.perplexity.ai/getting-started/pricing)

### Gaps
- Whether Exa `people` results always link to linkedin.com/in URLs (vs other profile sources) is not stated.
- Perplexity `people` output shape and source mix are undocumented on the pages fetched.
- Unverified (not checked this pass): reports that Jina AI was acquired by Elastic in late 2025, which may affect s.jina.ai's future.
