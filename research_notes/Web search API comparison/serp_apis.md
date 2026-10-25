# Google/Bing SERP APIs, official search APIs and self-hosted metasearch (state as of 2026-10-25)

Scope: date filtering for a server-side product that looks for recent public conversations (Reddit, X, LinkedIn, Facebook, forums) and public LinkedIn profiles. Facts are marked with sources. "Training knowledge" marks facts I know from before 2026 but could not re-verify in this session.

## Date filters: parameter names and reliability with `site:`

### Takeaway
Google-backed APIs all pass Google's own `tbs` string (`qdr:h/d/w/m/y`, `qdr:mN`, or `cdr:1,cd_min:M/D/YYYY,cd_max:M/D/YYYY`). DataForSEO takes it inside `search_param`. Brave and Grounding with Bing have native `freshness` parameters. SearXNG has only `time_range=day|month|year`. No source documents how reliably Google's date filter works together with `site:reddit.com`. The user's own test (1 non-Reddit result) is the only evidence, and it should be treated as a known failure mode.

### Cited Findings
- DataForSEO: date filtering goes in `search_param` as `tbs=qdr:x`, where x is `h` (past hour), `d` (24 h), `w` (week), `m` (month), `mn` (past n months, two digits allowed) or `y` (year). Custom range: `tbs=cdr:1,cd_min:mm/dd/yyyy,cd_max:mm/dd/yyyy`, in month/day/year order. Example request: `"search_param": "tbs=qdr:h"` on `/v3/serp/google/organic/live/advanced`. The help pages show the string both with and without a leading `&`. — [DataForSEO help: Google search engine parameters](https://dataforseo.com/help-center/google-search-engine-parameters-and-how-to-use-them/amp); [DataForSEO blog](https://dataforseo.com/blog/what-are-google-search-parameters-and-how-to-use-them-with-serp-api)
- DataForSEO silently unsets these Google parameters if they are passed in `search_param`: `lr`, `cr`, `as_qdr`, `as_sitesearch`, `as_occt`, `as_filetype`. So `as_qdr` (the other Google date parameter) does not work, and `as_sitesearch` cannot replace `site:`. — [DataForSEO docs: Google Organic live/advanced](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/)
- DataForSEO also documents `tbs=qdr:x` for Bing (h, d, w, m, mn, y) and Yahoo (d, w, m, mn, y; no h). — [DataForSEO help search results summary](https://dataforseo.com/help-center/yahoo-search-engine-parameters-and-how-to-use-them)
- SerpApi Google Search API: `tbs` is documented as the "(to be searched) parameter [that] defines advanced search parameters that aren't possible in the regular query field". Dates are given as an example, but the page shows no value syntax. `as_dt` is also listed as a supported advanced parameter. — [SerpApi Google Search API docs](https://serpapi.com/search-api)
- Serper: the serper.dev home page does not document a date filter. Its sample news results carry relative dates such as "2 weeks ago". — [serper.dev](https://serper.dev/). (Training knowledge, not re-verified: Serper's playground and API accept `tbs` with Google values such as `qdr:d`/`qdr:w`, sent as a JSON body field.)
- Bing Grounding (Azure AI Foundry Agents): `freshness` = `Day` / `Week` / `Month` (pages Bing *discovered* in the last 24 h / 7 d / 30 d), or a range `YYYY-MM-DD..YYYY-MM-DD`, or a single date. `count`: default 5, max 50. `market` (for example `en-US`) and `set_lang` are also available. — [Microsoft Learn: Grounding with Bing Search (classic)](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/tools/bing-grounding)
- Brave Search API (another notable index): `freshness` = `pd` (24 h), `pw` (7 d), `pm` (31 d), `py` (year), or a custom range `2022-04-01to2022-07-30`. `count` max 20, `offset` max 9 (0-based). — [Brave Search API docs: web search query](https://api-dashboard.search.brave.com/app/documentation/web-search/query)
- Google Custom Search JSON API: (training knowledge, not re-verified this session) `dateRestrict=d[N]|w[N]|m[N]|y[N]` and `sort=date`. The API is closed to new customers in any case (see the Status section).
- SearXNG: `time_range` = `day`, `month` or `year`. There is no `week` and no custom range. It works only "for engines which support it", and support per engine is shown on each instance's preferences page. — [SearXNG Search API docs](https://docs.searxng.org/dev/search_api.html)
- I found no published test or vendor statement on how Google's `tbs=qdr` behaves when combined with `site:reddit.com`. A targeted search returned nothing relevant. — [search attempt, no relevant results](https://habr.com/ru/post/651849/)

### Inferences
- The user's DataForSEO result (`site:reddit.com` + `&tbs=qdr:m` returned 1 non-Reddit result) suggests the `site:` restriction was lost or the query was mangled. Two possible causes are not verified. First, a leading `&` in `search_param` or URL encoding of the keyword may have broken it (DataForSEO decodes `%##` and `+` in `keyword`). Second, the operator may have been applied to a different query than intended. Things to test next: `search_param: "tbs=qdr:m"` with no `&`; Google's `after:YYYY-MM-DD` operator in the keyword instead of `tbs`; and the same query through SerpApi or Serper to see whether the problem is Google or DataForSEO.
- Bing's `freshness` filters on when Bing *discovered* a page, not when it was posted. Google's `qdr` similarly reflects index or crawl date per DataForSEO's wording ("indexed by Google within a particular timeframe"). An old Reddit thread that was re-crawled recently can pass either filter. Any date filter should therefore be followed by a check of the post's real date (from the platform's own data or the page).

### Gaps
- No source measured how reliably `tbs=qdr` works together with `site:` for reddit.com, linkedin.com, x.com or facebook.com.
- Serper's `tbs` support is not confirmed from an official 2026 doc page (serper.dev/pricing reportedly returns 404 and the docs live behind login).
- Whether Google's `before:`/`after:` operators count as "operators" for DataForSEO's x5 surcharge: they are not in DataForSEO's listed operator set, but this is unconfirmed.

## Do results carry a date?

### Takeaway
DataForSEO organic items have a `timestamp` field ("date and time when the result was published"). SerpApi shows `date` in several blocks, and in organic results when Google prints one. How often Reddit results carry a date could not be measured from public sources.

### Cited Findings
- DataForSEO organic element: `timestamp` = "date and time when the result was published", format `yyyy-mm-dd hh-mm-ss +00:00` (UTC). The doc does not say how the value is derived. — [DataForSEO docs: Google Organic live/advanced](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/)
- SerpApi's documented sample `organic_results` shows `position, title, link, redirect_link, displayed_link, thumbnail, favicon, snippet, snippet_highlighted_words, sitelinks, source`, with no `date` in the sample. `date` appears in `related_questions`, `things_to_know` and `perspectives` (for example "2 days ago", "Feb 23, 2023"). — [SerpApi Google Search API docs](https://serpapi.com/search-api). (Training knowledge: SerpApi adds `date` to an organic result when Google shows a date snippet.)
- Serper sample news results carry relative dates ("2 weeks ago"). — [serper.dev](https://serper.dev/)
- Grounding with Bing returns no raw results at all to developers (see the Status section), so there is no per-result date. — [Microsoft Learn](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/tools/bing-grounding)
- The Brave docs page does not show `age`/`page_age` in its example result. — [Brave docs](https://api-dashboard.search.brave.com/app/documentation/web-search/query) (training knowledge: Brave results usually include `age` and `page_age`.)

### Inferences
- Google usually prints a date snippet for Reddit threads ("3 days ago" or a date), so DataForSEO's `timestamp` and SerpApi's `date` are likely filled often for Reddit. This is unmeasured: run a sample of 50 to 100 queries before relying on it.

### Gaps
- No public data on the share of Reddit, LinkedIn or X results that carry a date in any API.

## `site:` and operators: support and surcharges (DataForSEO pricing in detail)

### Takeaway
All Google-scraping APIs pass `site:` through unchanged. Only DataForSEO charges extra for it: 5x the base price per operator used. Regular, advanced and HTML result types all cost the same.

### Cited Findings
- DataForSEO Google Organic SERP base prices, per SERP of up to 10 results: Standard queue $0.0006 ($0.60/1K, about 5 min, target 45 min); Priority queue $0.0012 ($1.20/1K, up to 1 min); Live $0.002 ($2.00/1K, up to 6 s). — [DataForSEO Google Organic SERP pricing](https://dataforseo.com/pricing/google-serp/google-organic-serp-api)
- "the choice between the regular, advanced, and HTML result types" is included in the base price. — [same](https://dataforseo.com/pricing/google-serp/google-organic-serp-api)
- Operator surcharge: "x5 base price per operator used", for `site:, inurl:, intitle:, intext:, filetype:, link:, define:, id:, info:, inanchor:, allinurl:, allintitle:, allintext:, allinanchor:`. The live docs say "the charge per task will be multiplied by 5". — [pricing](https://dataforseo.com/pricing/google-serp/google-organic-serp-api); [docs](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/)
  - Worked cost: one Live query with `site:reddit.com` = $0.002 x 5 = **$0.010**. Standard queue = $0.003. Two operators (for example `site:` plus `intitle:`) would presumably be x10 if the multiplier is per operator. The wording is "per operator used", but the exact stacking is not confirmed.
- Other DataForSEO surcharges: `calculate_rectangles` and `load_async_ai_overview` +1 base each; People Also Ask click depth +$0.00015 per click. Location, language and device do not change the price. Results that are not returned are refunded. — [pricing](https://dataforseo.com/pricing/google-serp/google-organic-serp-api)
- `keyword` max 700 characters. Encode `%` as `%25` and `+` as `%2B`. — [docs](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/)
- Kagi: the Search API supports most web-UI features including Lenses (site-scoped result sets). — [Kagi help: Search API](https://help.kagi.com/kagi/api/search.html)

### Inferences
- For a product running many `site:` queries, DataForSEO Live ($10/1K) costs more than Serper ($0.30 to $1.00/1K) or SerpApi Production ($10/1K), and about the same as SerpApi's lower tiers. Without operators, DataForSEO is the cheapest option.

### Gaps
- Whether two operators in one query cost x5 or x10.

## Results per request, pagination cost, latency

### Takeaway
Since September 2025, Google effectively serves 10 results per page, so every 10 results is a separately billed request at almost every vendor.

### Cited Findings
- Google stopped honoring `&num=100` around September 2025 (reported dates: early September or September 14, 2025; no official Google announcement). Fetching 100 results went from 1 request to 10. — [SEO Sherpa](https://seosherpa.com/google-just-killed-num-100-what-seos-need-to-know/); [Traject Data](https://trajectdata.com/navigating-googles-num100-removal-what-it-means-for-serp-monitoring/); [DataForSEO update notice](https://dataforseo.com/update/google-organic-serp-api-critical-updates-depth)
- DataForSEO: `depth` default 10, max 200, "+1 base price per each additional 10 results". `max_crawl_pages` max 100, charged per page crawled. — [docs](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/); [pricing](https://dataforseo.com/pricing/google-serp/google-organic-serp-api)
- SerpApi: pagination by `start` (0, 10, 20 ...). Each page is a separate search. — [SerpApi docs](https://serpapi.com/search-api)
- Serper: 1 credit per query of up to 10 results. 11 to 100 results cost 2 credits (third-party report). Claims latency of "1-2 seconds". — [serper.dev](https://serper.dev/); [ColdIQ (third-party)](https://coldiq.com/blog/serper-pricing)
- DataForSEO latency: Live up to 6 s, Priority up to 1 min, Standard about 5 min. — [pricing](https://dataforseo.com/pricing/google-serp/google-organic-serp-api)
- Brave: `count` max 20, `offset` max 9. Grounding with Bing: `count` max 50 (default 5). — [Brave](https://api-dashboard.search.brave.com/app/documentation/web-search/query); [Microsoft Learn](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/tools/bing-grounding)

### Gaps
- SerpApi and SearchAPI.io median latency; not found on the official pages fetched.

## Price per search in 2026, free tiers, rate limits

### Takeaway
Cheapest Google SERP is DataForSEO Standard at $0.60/1K (no operators) and Serper at $0.30 to $1.00/1K (prepaid). SerpApi costs $10 to $25/1K at low volume. Kagi is $12/1K. Google CSE is $5/1K but closed to new customers.

### Cited Findings
- **SerpApi** (official): Free $0 / 250 searches/mo / 50 per hour; Starter $25 / 1,000 / 200 per hour; Developer $75 / 5,000 / 1,000 per hour; Production $150 / 15,000 / 3,000 per hour; Big Data $275 / 30,000; Searcher $725 / 100,000; Volume $1,475 / 250,000; Infrastructure $2,750 / 500,000; Cloud 1M $3,750. — [SerpApi pricing](https://serpapi.com/pricing)
- **Serper**: 2,500 free queries, no credit card (official). — [serper.dev](https://serper.dev/). Packs (third-party, the official pricing page reportedly 404s as of 2026-07-17): $50 / 50K ($1.00/1K), $375 / 500K ($0.75), $1,250 / 2.5M ($0.50), $3,750 / 12.5M ($0.30). Credits expire after 6 months. — [ColdIQ](https://coldiq.com/blog/serper-pricing); [apiserpent](https://apiserpent.com/blog/serper-pricing-credits-explained)
- **DataForSEO**: $0.0006 / $0.0012 / $0.002 per SERP (Standard / Priority / Live), x5 per operator. — [pricing](https://dataforseo.com/pricing/google-serp/google-organic-serp-api)
- **Kagi Search API**: $12 per 1,000 requests, pay as you go. Billing is invoiced every 30 days or at $100. Extract API $4/1K pages. No free credits mentioned. Signup and keys are on the API dashboard; there is no mention of invite-only access. — [Kagi API pricing](https://kagi.com/api/pricing); [Kagi help](https://help.kagi.com/kagi/api/search.html)
- **Google Custom Search JSON API**: 100 queries/day free, then $5 per 1,000, up to 10k/day; existing customers only. — [Google CSE overview](https://developers.google.com/custom-search/v1/overview)
- **Bright Data SERP**: about $1.50/1K pay as you go, about $1/1K at volume; a "Fast Search API" at $0.75/1K; reportedly a 5,000-result/month free tier. All figures are third-party. — [casrai guide](https://casrai.org/guides/bright-data-pricing); [usagepricing](https://usagepricing.com/blueprint/bright-data)
- **ScrapingDog**: third-party figures conflict, from $0.30 to $2.00 per 1K. — [apiserpent comparison](https://apiserpent.com/blog/serp-api-pricing-comparison); [octoparse](https://www.octoparse.com/blog/best-serp-api)
- **SearchAPI.io**: only a $40/month entry figure was found; per-search rate unverified. — [cyberyozh](https://app.cyberyozh.com/blog/best-search-api-providers/)
- **Zenserp**: no 2026 pricing found.

### Gaps
- Official 2026 price pages for Serper, ScrapingDog, SearchAPI.io, Zenserp and Bright Data were not fetched or verified.
- Serper's QPS rate limit (training knowledge: about 50 to 300 QPS depending on pack; unverified).

## Status: Bing Web Search API, Google Custom Search, Kagi

### Takeaway
Bing Search APIs were retired on 2025-08-11. The replacement, Grounding with Bing in Azure AI Foundry Agents, returns no raw results, so it cannot serve as a SERP feed. Google Custom Search JSON API is closed to new customers and shuts down for everyone on 2027-01-01. Kagi's API is open on a pay-as-you-go basis at $12/1K.

### Cited Findings
- Bing Search APIs retired on August 11, 2025. Instances were shut down and the product was closed to new customers. Microsoft points users to Grounding with Bing Search in Azure AI Agents. — [Microsoft lifecycle announcement](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement); [ppc.land](https://ppc.land/microsoft-ends-bing-search-apis-on-august-11-alternative-costs-40-483-more/)
- Grounding with Bing: "Developers and end users don't have access to raw content returned from Grounding with Bing Search". It "does NOT return the tool output to developers and end users". It is "designed to retrieve real-time information from web, NOT specific web domains". Citations and the Bing query URL "must be retained and displayed in the exact form provided by Microsoft". Only paid or pay-as-you-go Azure subscriptions are eligible. Query data leaves the Azure compliance boundary. Billing counts tool calls per run. Supported models: Azure OpenAI models except gpt-4o-mini 2024-07-18 and gpt-5 models. The classic agents are deprecated and retire on March 31, 2027; Microsoft now recommends its newer "Web Search tool". — [Microsoft Learn (updated 2026-07-11)](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/tools/bing-grounding)
- Grounding with Bing price: not verified. The pricing URL redirected to a 404. (Training knowledge, 2025: about $35 per 1,000 transactions for Grounding with Bing Search; treat as unverified.) — [ppc.land headline "alternative costs 40-483% more"](https://ppc.land/microsoft-ends-bing-search-apis-on-august-11-alternative-costs-40-483-more/)
- Google Custom Search JSON API: "closed to new customers". "Existing Custom Search JSON API customers have until January 1, 2027 to transition". Google names Vertex AI Search as the alternative for up to 50 domains; for full-web search, customers must contact Google. — [Google CSE overview](https://developers.google.com/custom-search/v1/overview)
- Third-party reports: the shutdown was announced 2026-01-20; new projects get HTTP 403; Vertex AI Search is being renamed ("Agent Search" under Gemini Enterprise Agent Platform); full-web search is partner-only. — [Brave](https://brave.com/learn/google-api-shutdown/); [dev.to](https://dev.to/markhuang-ai/googles-custom-search-api-dies-in-2027-a-drop-in-isnt-a-migration-9b7); [Search Engine Journal](https://www.searchenginejournal.com/google-documents-partner-only-api-for-full-web-search-results/)
- Kagi: $12/1K, self-serve API dashboard, `POST /search`, responses carry a trace ID, and the API can return markdown extraction of top results in one request. The API "inherits settings from your account". — [Kagi help](https://help.kagi.com/kagi/api/search.html); [Kagi pricing](https://kagi.com/api/pricing)

### Inferences
- There is no official Google or Bing raw-results API left for a new customer in 2026. Raw Google results now come only from scraping vendors (Serper, SerpApi, DataForSEO, Bright Data and others) or from independent indexes (Brave, Kagi).

### Gaps
- Kagi Search API parameters (date filter, `limit`) and whether results include a published date. The OpenAPI reference was not reachable as text.
- Official Grounding with Bing price in 2026.

## Terms: storing results, LLM use, legal risk of scraping-based SERP APIs

### Takeaway
Scraping-based Google APIs carry live legal risk: Google sued SerpApi in December 2025, and the case is still undecided. The first round went SerpApi's way (DMCA claims dismissed, July 2026). SerpApi offers a "Legal Shield" on its $150+ plans. Grounding with Bing forbids access to raw results and requires its display format, so it does not fit a store-the-link pipeline.

### Cited Findings
- Google sued SerpApi on 2025-12-19 (N.D. Cal.), alleging it circumvented security measures to take copyrighted content. On 2026-07-20 Judge Yvonne Gonzalez Rogers dismissed the DMCA claims with leave to amend, reasoning that URLs, snippets and factual index data are public facts, not copyrighted works. Google amended on 2026-08-10, adding claims about licensed content. SerpApi moved to dismiss again on 2026-08-25. No ruling on that motion found. — [seroundtable](https://www.seroundtable.com/google-amends-serpapi-lawsuit-41860.html); [gigazine](https://www.gigazine.net/gsc_news/en/20260723-google-loses-lawsuit-against-serpapi); [SerpApi blog (party's own account)](https://serpapi.com/blog/google-v-serpapi-the-court-granted-our-motion-to-dismiss.md); [ppc.land](https://ppc.land/texas-api-firm-strikes-back-after-googles-dmca-web-scraping-lawsuit/)
- SerpApi U.S. Legal Shield: "up to $2 million in coverage" for scraping and parsing search-engine data, on the Production plan ($150/mo) and above. — [SerpApi pricing](https://serpapi.com/pricing)
- Grounding with Bing terms: no raw content; citations and query URL must be displayed in Microsoft's exact form. — [Microsoft Learn](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/tools/bing-grounding); [Grounding legal terms](https://www.microsoft.com/en-us/bing/apis/grounding-legal#use-and-display-requirements)

### Inferences
- Storing only the link, title and snippet (Meelu's current design) is closest to the "public facts" reasoning in the July 2026 ruling. The ruling is interim and covers only DMCA claims.
- Contract or ToS claims against end users of scraping APIs were not reported in any source found.

### Gaps
- Exact storage and LLM-use clauses in the ToS of Serper, DataForSEO, Kagi and Brave were not reviewed.

## SearXNG self-hosted: engines, reliability, `time_range`

### Takeaway
SearXNG is free and offers JSON output, but from a single server IP the Google engine is effectively blocked (CAPTCHA/429). A July 2026 test found that only DuckDuckGo answered reliably. Its date filter is coarse (`day|month|year`) and depends on the engine.

### Cited Findings
- API parameters: `q, categories, language, pageno, time_range, format, safesearch, theme`. `format=json|csv|rss` must be enabled in `settings.yml` (otherwise 403), and many public instances disable it. — [SearXNG docs](https://docs.searxng.org/dev/search_api.html)
- `time_range`: `day`, `month`, `year`, "for engines which support it". — [SearXNG docs](https://docs.searxng.org/dev/search_api.html)
- Hands-on test, July 2026, single IP: Google returned zero parseable results; Brave and Startpage were suspended; only DuckDuckGo answered reliably. The author concluded that proxies or a managed SERP API are needed. — [apiserpent test](https://apiserpent.com/blog/searxng-self-hosted-serp-api-tested)
- VPS IPs are challenged more often than home IPs; the CAPTCHA comes from the upstream engine. — [SSD Nodes guide (Sept 2026)](https://www.ssdnodes.com/learn/lang/de/fix-searxng-engine-captcha-errors)
- Google has blocked Searx instances with CAPTCHAs since 2019. — [Wikipedia: Searx](https://en.wikipedia.org/wiki/Searx)

### Inferences
- On a Coolify VPS, SearXNG would only be a DuckDuckGo/Bing-scrape proxy with weak date filtering. It is not a dependable source for `site:reddit.com` recency queries.

### Gaps
- No official SearXNG statement on the current state of the Google engine.
- Which engines honor `time_range` (check per instance in its preferences page).
