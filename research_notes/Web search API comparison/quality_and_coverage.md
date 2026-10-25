# Web search API result quality and Reddit/LinkedIn/X coverage (as of 2026-10-25)

## Benchmarks: which evaluations compare search APIs, what they show, and how independent they are

### Takeaway
No neutral benchmark covers all 13 APIs. The one close to independent (AIMultiple) finds Brave, Firecrawl, Exa and Parallel Pro statistically tied, with Tavily, Perplexity and SerpAPI somewhat behind. Every other widely cited number comes from a vendor (Parallel, Exa, Valyu, Tavily, Keenable, Brave, You.com), and vendor numbers conflict sharply. Example: Exa scores 24% on FreshQA in Valyu's harness and 78% in Parallel's. None of these benchmarks measures social or forum coverage.

### Cited Findings
**Close to independent**
- AIMultiple "Agentic Search" benchmark. Run by Ekrem Sarı and Hazal Şimşek. Article dated 13 May 2026, but the results are a December 2025 snapshot that was not re-run. Method: 100 AI/LLM queries in 6 categories (only 10 are "real-time events"), top 5 results per API, GPT-5.2 as judge, about 10% of judgments checked by humans, bootstrap 95% CIs. Agent Scores: Brave 14.89, Firecrawl 14.58, Exa 14.39, Parallel Pro 14.21, Tavily 13.67, Parallel Base 13.50, Perplexity 12.96, SerpAPI 12.28. The top four are statistically indistinguishable; the only clear gap is Brave over Tavily. Latency ran from 669 ms (Brave) to 13.6 s (Parallel Pro). Disclosed conflict: SerpApi pays for AIMultiple's benchmarking subscription. Reddit and forums are not tested. — [AIMultiple](https://aimultiple.com/agentic-search)
- A secondary write-up (Michael Livshits, 26 Mar 2026) dates the AIMultiple run to "Feb 2026", which conflicts with AIMultiple's own "Dec 2025 snapshot". It also mentions a Proxyway comparison of 15 providers (Mar 2026) without details. Livshits ran no tests himself. — [dev/michael](https://michaellivs.com/blog/web-search-for-agents-2026/)

**Vendor-run**
- Parallel (benchmark page, Search API run 9 Sep 2026, LLM judge, samples of 50 to 100 questions). SimpleQA Verified: Parallel Advanced/Basic 97%, Perplexity 94–95%, Tavily 92–94%, Exa 91%. BrowseComp (50 questions): Parallel Advanced 74% at $399 CPM, Perplexity frontier 74% at $275 CPM, Exa 70% at $971, Tavily 66% at $935. WideSearch: Parallel Advanced 57.6, Exa and Tavily 55.9. The Task API runs (26 Aug 2026) also favor Parallel. — [Parallel benchmarks](https://parallel.ai/benchmarks)
- Parallel's article pages also describe a BrowseComp run with Parallel Turbo 51%, Brave 38.3%, Exa Instant 33.7% and Tavily Ultra Fast 19.3%. This is on Parallel's own site and was seen only as a search snippet, not fetched. — [Parallel article](https://parallel.ai/articles/best-ai-search-for-agents)
- Valyu (vendor). FreshQA, Aug test set: Valyu 79%, Parallel 52%, Google 39%, Exa 24%. SimpleQA: Valyu 94%, Parallel 93%, Exa 91%, Google 38%. Answers were scored by Gemini 2.5 Pro, Claude Sonnet 4 and GPT-4.1. — [Valyu benchmarks](https://www.valyu.ai/benchmarks); [Valyu blog](https://www.valyu.ai/blogs/benchmarking-search-apis-for-ai-agents)
- Tavily (vendor) quotes Parallel's harness showing FreshQA Exa 78% and Parallel Advanced 79%. That is far from Valyu's 24% for Exa, so FreshQA results depend heavily on the harness. — [Tavily blog](https://tavily.com/blog/exa-vs-parallel-benchmarking-retrieval-apis-for-ai-agents-in-2026)
- Keenable SELECT (vendor; Keenable ranks itself). The report compiles 22 observations as of 2026-09-01 from samples of 20 to 50 questions. Exa led recall on a 50-question SimpleQA test (64%). Tavily scored highest on judged relevance in the FreshQA tests (~64–71). The report itself says it is "not a league table". — [Keenable](https://select.keenable.ai/r/ai-search-providers-result-quality-vs-cost/3x7Anh6bM03XxAnyhQMpxA)
- Exa (vendor) publishes "best AI search APIs" and a People Search benchmark: 63% on 1,400 people queries vs 30% for Parallel. The benchmark is open-sourced. — [Exa people search benchmark](https://exa.ai/blog/people-search-benchmark); [Exa blog](https://exa.ai/blog/best-ai-search-apis)
- A search summary cited an "Openbenchmarks" Sept 2026 latency/accuracy table (Exa Fast 99.3% at 652 ms, Parallel Turbo 71.3% at 348 ms, Brave LLM-context 94.0%, Tavily Basic 87.7% at 1.88 s). I could not identify or verify who runs it. — [search result, source not confirmed](https://www.firecrawl.dev/blog/best-web-search-apis)

**Pricing snapshot (Mar 2026, secondary).** Brave $5/1k; Exa $5/1k; Parallel $0.005/request; SerpAPI $75 per 5k; Serper $0.30–1.00/1k; DataForSEO $0.60/1k; Perplexity Sonar $5/1k; Tavily $0.008/credit. — [dev/michael](https://michaellivs.com/blog/web-search-for-agents-2026/)
- Index ownership: Brave, Exa, Parallel and You.com run their own indexes. SerpAPI, Serper and DataForSEO scrape Google. Firecrawl has no index and fetches live. Tavily's claim of a live-web index is questioned. — [dev/michael](https://michaellivs.com/blog/web-search-for-agents-2026/)
- Tavily: Nebius announced an agreement to acquire it on 10 Feb 2026. — [rhumb.dev / dev.to](https://rhumb.dev/blog/exa-vs-tavily-vs-serper-vs-brave-search)

### Inferences
- The benchmarks use factual QA sets (SimpleQA, BrowseComp, FreshQA). They do not test "find recent forum threads about topic X", so their rankings tell us little about our use case.
- Samples of 50 to 100 questions and LLM judges mean gaps of a few points are noise. AIMultiple says this directly.
- Each vendor wins its own benchmark. Treat vendor tables as directional only.

### Gaps
- No benchmark found for DeepSeek Search, Kagi API, Jina search or You.com run by anyone other than the vendor.
- I did not find an academic paper that compares commercial search APIs head to head.
- I did not check the Proxyway Mar 2026 comparison or You.com's and Brave's own benchmarks.

## Freshness: how quickly each index picks up new pages (especially new Reddit threads)

### Takeaway
I found no measured test of time-to-index for new Reddit threads on any API. The only indirect evidence: Google-backed APIs are said to be fresher than neural indexes like Exa, and Exa's FreshQA score varies by harness from 24% to 78%. Reddit's own court test shows that Google-indexed Reddit content reached Perplexity "within hours".

### Cited Findings
- In its lawsuit, Reddit created a post visible only to Google's crawler. It appeared in Perplexity's results within hours, showing that Google-SERP-derived pipelines pick up Reddit posts within hours. — [Memeburn](https://memeburn.com/reddit-says-ai-bots-killed-its-rss-feeds/)
- Exa's index docs say coverage is "refreshed continuously" and give no latency figures. — [Exa index docs](https://exa.ai/docs/reference/the-exa-index)
- Exa People index: the API reference says it is refreshed weekly; marketing claims 50M+ updates per week. — [Exa changelog](https://docs.exa.ai/changelog) (via search summary)
- Comparison blogs (mostly from vendors or affiliates) say Google-backed engines such as Serper beat Exa on high-freshness content, and that Exa is strongest where topical similarity matters more than recency. None measured this. — [rhumb.dev](https://rhumb.dev/blog/exa-vs-tavily-vs-serper-vs-brave-search); [apiserpent](https://apiserpent.com/blog/serp-api-vs-tavily-exa-ai-agents)
- Livshits notes Tavily has reported issues with cached results and JS-rendered pages, and that Exa's neural index struggles with recency. — [dev/michael](https://michaellivs.com/blog/web-search-for-agents-2026/)
- FreshQA results conflict: Exa 24% (Valyu) vs 78% (Parallel harness via Tavily). — [Valyu](https://www.valyu.ai/benchmarks); [Tavily](https://tavily.com/blog/exa-vs-parallel-benchmarking-retrieval-apis-for-ai-agents-in-2026)

### Inferences
- For "threads from the last 24 to 72 hours", the Google SERP resellers (Serper, SerpAPI, DataForSEO) are probably freshest because Google crawls Reddit under its license. That route is also the one Reddit is suing over (see next section).
- An own-index engine blocked by Reddit's robots.txt cannot be fresh on Reddit, whatever its general freshness.

### Gaps
- No public data on hours or days to index for Brave, Exa, Parallel, Tavily, You.com, Kagi or DeepSeek. The only way to settle this is our own test: post or locate known new threads, then poll each API.

## Reddit: licensing, crawler blocking, lawsuits, and which indexes still carry recent threads

### Takeaway
Since 1 July 2024 Reddit's robots.txt blocks every crawler except licensed ones (Google; OpenAI has a separate license). So independent indexes (Bing and its downstream APIs, DuckDuckGo, Brave, which follows Googlebot rules but is not Google, and likely Exa and others) have little or no fresh Reddit content. Google-SERP scrapers still return Reddit, but Reddit is suing SerpApi, Oxylabs, AWMProxy and Perplexity over exactly that route. Reddit is also closing its free API (March 2027) and RSS (13 Nov 2026), and the Google and OpenAI licenses are up for renewal in 2026.

### Cited Findings
- Reddit's updated robots.txt blocks all search engines and AI bots except Google. Microsoft said Bing stopped crawling Reddit after the change took effect on 1 July 2024. DuckDuckGo, Mojeek and Qwant showed little or no recent Reddit content. Reddit said the block is "not at all related" to the Google deal and is about engines that won't make enforceable promises on AI use. — [9to5Google](https://9to5google.com/2024/07/24/reddit-search-engine-block-google-deal/); [Windows Central](https://windowscentral.com/software-apps/bing-blocked-by-reddit-breaking-search-results-for-everyone-but-google); [Tom's Guide](https://www.tomsguide.com/computing/search-engines/google-is-now-the-only-search-engine-that-shows-recent-reddit-posts-in-results-heres-why); [SEJ](https://www.searchenginejournal.com/reddit-limits-search-engine-access-google-remains-exception/523131/)
- Brave's crawler uses no separate user agent and follows Googlebot's robots.txt rules: "If a domain or page is not crawlable by Googlebot, Brave's bot won't crawl it either." It does not say how Reddit is handled. — [Brave Search help](https://search.brave.com/help/brave-search-crawler)
- Google–Reddit deal: signed Feb 2024, about $60M/yr. OpenAI partnership about $70M/yr. Both up for renewal; Reddit reportedly considered cutting off Google's AI access (reported July 2026) and is pushing usage-based pricing. Wells Fargo estimates about $550M combined after renegotiation. — [CNBC (403 on fetch; headline via search)](https://www.cnbc.com/2026/07/22/reddit-stock-google-ai-content-deal.html); [Memeburn](https://memeburn.com/reddit-says-ai-bots-killed-its-rss-feeds/); [Winbuzzer](https://winbuzzer.com/2026/07/23/reddit-weighs-tighter-google-ai-access-in-renewal-talks-xcxwbn/)
- Reddit API and RSS shutdown (reported 12 Oct 2026): RSS stops 13 Nov 2026; no new public API requests after 31 Oct 2026; unregistered access starts closing 12 Jan 2027; full closure March 2027 without registration or a written agreement. Unauthenticated .json endpoints are already off. — [Memeburn](https://memeburn.com/reddit-says-ai-bots-killed-its-rss-feeds/); [Startup Fortune](https://startupfortune.com/reddit-is-cutting-off-free-api-and-rss-access-while-keeping-google-and-openai-paying/)
- Reddit v. Perplexity, SerpApi, Oxylabs, AWMProxy: filed 22 Oct 2025 in S.D.N.Y. under the DMCA's anti-circumvention provisions. Alleges scraping Reddit content out of Google SERPs by getting around Google's SearchGuard. SerpApi alone is alleged to have pulled 784M pages (1–6 July 2025) and 1.05B (7–13 July 2025). — [Bloomberg Law](https://news.bloomberglaw.com/ip-law/reddit-sues-perplexity-others-over-alleged-data-scraping); [PPC Land](https://ppc.land/reddit-sues-data-scrapers-and-perplexity-over-unauthorized-content-access/)
- A report says Judge Engelmayer largely denied SerpApi's motion to dismiss on 31 July 2026. The only source is a crypto-news aggregator, so it is unverified. — [KuCoin flash](https://www.kucoin.com/news/flash/reddit-lawsuit-against-serpapi-survives-dismissal-motion)
- Reddit v. Anthropic: filed June 2025 in San Francisco Superior Court (contract, unjust enrichment, trespass). Reddit alleges more than 100,000 bot accesses after Anthropic said it had stopped. I found no ruling. — [MediaPost](https://www.mediapost.com/publications/article/406433/reddit-sues-anthropic-for-allegedly-scraping-data.html); [Maginative](https://www.maginative.com/article/reddit-sues-anthropic-for-allegedly-scraping-its-data-without-permission/)
- Exa: its index docs list news, blogs, transcripts and GitHub, with no social platforms. Exa supports `excludeDomains` (reddit.com is a common example), but I found no statement that Exa removed Reddit. — [Exa index docs](https://exa.ai/docs/reference/the-exa-index); [Sim docs](https://docs.sim.ai/integrations/exa)

### Inferences
- Exa returning zero reddit.com results on 2026-10-25 fits the robots.txt block: an own-index crawler that respects robots.txt cannot have recent Reddit threads. Expect the same from Brave (Googlebot rules, but it is not Google), Bing-backed APIs, Kagi (which partly relies on Brave and others) and You.com. Not confirmed per vendor.
- Only Google-backed routes reliably carry recent Reddit: the Serper, SerpAPI and DataForSEO SERP scrapers, and LLM search tools built on Google/OpenAI licenses. Using SERP scrapers for Reddit is the exact conduct in active litigation. Storing only link, title and snippet (as Meelu does) lowers exposure but is not legally tested.
- If the Google license is not renewed, or is narrowed to exclude AI use, Reddit coverage via Google could change. Watch the renewal.

### Gaps
- No vendor documentation found that states Reddit coverage for Brave, Tavily, Parallel, Perplexity Search API, You.com, Jina, Firecrawl search, DeepSeek or Kagi. Needs our own probe queries (`site:reddit.com` plus a date filter).
- I could not verify the SerpApi dismissal ruling or the current status of the Perplexity case from a primary source (docket or major outlet).

## LinkedIn and X: which indexes return public profiles and recent posts, and legal issues

### Takeaway
Exa is the only API with an explicit people index (1B+ profiles from LinkedIn and other sources, launched Dec 2025, refreshed weekly). Google-SERP APIs return linkedin.com/in pages that Google has indexed. For recent X posts, xAI's `x_search` tool is the only first-party route I found. Legally, LinkedIn aggressively sues scrapers (Proxycurl shut down July 2025, ProAPIs sued Oct 2025), but those cases target fake-account or logged-in scraping, not storing search-result links.

### Cited Findings
- Exa People Search launched Dec 2025 and replaced the LinkedIn-only category. It claims 1B+ public professional profiles aggregated from LinkedIn, company pages and more. Refresh is weekly per the API reference. It supports no date, text or domain filters. — [Exa changelog](https://docs.exa.ai/changelog); [Exa people benchmark](https://exa.ai/blog/people-search-benchmark)
- Crustdata (a competitor) tells of a VC fund that ran 500 leads through Exa and found about one useful. This is an anecdote, not a test. — [Crustdata](https://crustdata.com/blog/why-exa-doesnt-work-for-structured-people-search)
- LinkedIn v. Proxycurl: filed Jan 2025. Proxycurl shut down by 4 July 2025, and a permanent injunction required it to delete its LinkedIn data. LinkedIn's argument was that the data was available only to logged-in members via fake accounts. LinkedIn sued ProAPIs in Oct 2025 over an "industrial-scale fake account mill". — [Social Media Today](https://www.socialmediatoday.com/news/linkedin-wins-legal-case-data-scrapers-proxycurl/756101/); [Bloomberg Law](https://news.bloomberglaw.com/artificial-intelligence/linkedins-war-against-bot-scrapers-ramps-up-as-ai-gets-smarter); [Nubela founder post](https://nubela.co/blog/what-is-proxycurl-api-now-in-2026-im-the-founder/)
- xAI: the old Live Search (`search_parameters`) now returns 410. X search is now the `x_search` tool in the Responses API, with handle allow/deny lists and date ranges. One test measured about 45 s per call. — [Vercel AI SDK xAI provider](https://ai-sdk.dev/providers/ai-sdk-providers/xai); [APIYI docs](https://docs.apiyi.com/en/api-capabilities/grok/web-search)

### Inferences
- For linkedin.com/in discovery, Google-SERP APIs (through `site:linkedin.com/in` queries) and Exa's people category are the practical options. Storing only the URL, title and snippet from a search result is a different act from logged-in scraping, which is what LinkedIn's wins targeted. Still, it is not settled law.
- Recent X posts are poorly covered by general indexes, which is expected since X restricts crawling. xAI `x_search` is the licensed route but is slow and returns LLM-synthesized output.

### Gaps
- No independent test found of linkedin.com/in recall across APIs.
- No evidence found on X post coverage in Brave, Exa, Tavily or Parallel.
- No legal analysis found specific to storing search-snippet metadata for LinkedIn or X.

## Practitioner comparisons (2025–2026), especially for Reddit/forum discovery

### Takeaway
Practitioner write-ups mostly repeat the AIMultiple and vendor numbers and agree on: Brave, Exa and Parallel at the top, Tavily convenient but weaker, Serper and DataForSEO cheapest for Google results. None tests Reddit or forum discovery. Evidence here is thin.

### Cited Findings
- Livshits (Mar 2026) recommends starting with Parallel (free tier), then comparing against Brave and Exa. He ran no tests and does not mention Reddit or LinkedIn. — [dev/michael](https://michaellivs.com/blog/web-search-for-agents-2026/)
- Comparison posts on dev.to, rhumb.dev, NomadLab and others are mostly from vendors or affiliates and contain no measured Reddit or forum tests. — [dev.to](https://dev.to/supertrained/exa-vs-tavily-vs-serper-vs-brave-search-for-ai-agents-an-score-comparison-2l1g); [NomadLab](https://nomadlab.cc/blog/2026/05/best-ai-search-apis-2026-tavily-exa-serper-firecrawl)
- Many "best search API 2026" lists are written by vendors: Firecrawl, Parallel, Exa, Olostep, Serpex. — [Firecrawl](https://www.firecrawl.dev/blog/best-web-search-apis); [Parallel](https://parallel.ai/articles/best-web-search-api); [Exa](https://exa.ai/blog/best-ai-search-apis)

### Inferences
- The decision for Meelu (recent Reddit, X, LinkedIn and forum threads) cannot be made from published benchmarks. A small internal probe set of about 50 queries is needed, scoring for each API the share of results under 7 days old, the share from reddit.com, and linkedin.com/in recall.

### Gaps
- I did not search Hacker News, r/LocalLLaMA or r/SEO threads directly (tool-call budget). Practitioner Reddit and HN evidence remains uncollected.
- No 2025–2026 practitioner test found that targets Reddit or forum discovery.
