# Social post data access routes for a small SaaS (Reddit, X, LinkedIn, Facebook), October 2026

## Reddit: official API, 2026 shutdown schedule, licensing, Pushshift, .json, lawsuits

### Takeaway
Reddit announced on 30 Sep 2026 that RSS ends 13 Nov 2026, new public Data API requests stop 31 Oct 2026, unregistered apps lose access from 12 Jan 2027 and the public Data API closes in March 2027. These dates are confirmed by TechCrunch and others, which link the primary r/redditdev and r/modnews posts. I could not open those posts myself (reddit.com blocked the fetch). After March 2027, social listening tools need a written commercial deal with Reddit. Reddit is also suing scrapers and their resellers, and those suits are mostly surviving early motions. Scraping Reddit, directly or through a vendor, is now high risk.

### Cited Findings
**2023 baseline**
- June 2023: Reddit set paid API usage at $0.24 per 1K calls from 1 July 2023 for apps needing more than the free limits — [Reddit post by u/spez, mirror](https://reddit.rtrace.io/r/reddit/comments/145bram/addressing_the_community_about_changes_to_our_api/jnk2b39/?context=3); [Wikipedia: Reddit API controversy](https://en.wikipedia.org/wiki/Reddit_API_controversy)
- Free tier: 100 queries per minute per OAuth client, reported as limited to non-commercial use — [Octolens](https://octolens.com/blog/reddit-api-pricing); [Xpoz](https://www.xpoz.ai/blog/guides/reddit-api-pricing-tiers-and-alternatives/) (vendor blogs)
- Commercial terms: one vendor blog claims a $12,000/year minimum. Another says there is no published rate card and every deal is negotiated. Neither is confirmed by Reddit — [apiserpent](https://apiserpent.com/blog/best-reddit-api-providers-2026); [socialcrawl](https://www.socialcrawl.dev/blog/reddit-data-api-2026.md)

**2026 changes (announced 30 Sep 2026)**
- TechCrunch dates: RSS ends 13 Nov 2026. Approved third-party apps and bots must register by 12 Jan 2027 or lose access. Public API access ends March 2027. Reddit's RSS reason, quoted: "common surface for large-scale scraping and automated abuse". The article links the primary posts at https://www.reddit.com/r/redditdev/comments/1wubcvf/moving_data_api_apps_to_the_developer_platform/ and https://www.reddit.com/r/modnews/comments/1wubgvt/continuing_our_infrastructure_updates_whats/, plus registration at https://developers.reddit.com/app-registration — [TechCrunch, 30 Sep 2026](https://techcrunch.com/2026/09/30/reddit-is-killing-rss-feeds-ending-public-api-access-because-of-ai-bots/)
- TechCrunch says social listening, research and AI assistant tools will need commercial deals with Reddit after March 2027 — [TechCrunch](https://techcrunch.com/2026/09/30/reddit-is-killing-rss-feeds-ending-public-api-access-because-of-ai-bots/)
- Full timeline from PPC Land:
  - Around June 2026: unauthenticated .json endpoints shut down ("can be used to scrape Reddit without accountability"); logged-in access unchanged.
  - August 2026: Reddit announced Data API apps would move to Devvit.
  - 31 Oct 2026: new public API requests stop.
  - 10 Nov 2026: progress update.
  - 13 Nov 2026: RSS ends.
  - 30 Nov 2026: migration bounty registration closes.
  - 12 Jan 2027: access closes for unregistered apps.
  - 23 Feb 2027: progress update.
  - March 2027 (no day given): public Data API closes.
  - More than 14,000 apps have registered. The $1M migration program pays $1,000 per migrated app. Devvit is TypeScript only, and Reddit said Python support is not on its roadmap. Partners with written agreements (accessibility apps, some mobile clients) are exempt — [PPC Land](https://ppc.land/reddit-to-halt-public-data-api-access-in-march-2027-as-14-000-apps-register/)
- Same schedule elsewhere: [Unite.AI](https://www.unite.ai/reddit-sets-dates-to-retire-rss-feeds-and-close-public-api-access/); [Slashdot](https://tech.slashdot.org/story/26/09/30/1841213/reddit-is-killing-rss-feeds-ending-public-api-access); [MediaNama](https://www.medianama.com/2026/10/223-reddit-rss-feeds-public-api-bots/); [Adgully](https://www.adgully.com/post/21645/reddit-to-shut-down-rss-feeds-by-november-2026-and-retire-public-api-by-march-2027)
- Conflict: Wikipedia was reported as giving November 2026 for the API closure. All the news reporting says March 2027 — [Wikipedia](https://en.wikipedia.org/wiki/Reddit_API_controversy)
- Old Reddit will be limited to logged-in moderators and recent users. TechCrunch gives the window as both 90 days→6 months and 3→6 months — [TechCrunch](https://techcrunch.com/2026/09/30/reddit-is-killing-rss-feeds-ending-public-api-access-because-of-ai-bots/)

**Data licensing**
- Known licensees: Google (about $60M/yr, Feb 2024, reported in renewal talks) and OpenAI (May 2024). Licensees must connect to a Compliance API that tells them about deletions — [PPC Land](https://ppc.land/reddit-to-halt-public-data-api-access-in-march-2027-as-14-000-apps-register/)
- Reddit's "other revenue", which includes data licensing, was $43M in Q2 2026, up 24% year on year — [TechCrunch](https://techcrunch.com/2026/09/30/reddit-is-killing-rss-feeds-ending-public-api-access-because-of-ai-bots/)

**Pushshift**
- Since 2023, Pushshift is open only to Reddit-approved moderators, for moderation use only. Requests go through r/pushshiftrequest — [r/pushshift mirror, Jun 2023](https://reddit.rtrace.io/r/pushshift/comments/14ei799/pushshift_live_again_and_how_moderators_can)

**Lawsuits**
- Reddit v. SerpApi, Oxylabs, AWMProxy, Perplexity (SDNY, filed 22 Oct 2025): on 31 Jul 2026 Judge Engelmayer "predominately" denied SerpApi's and Perplexity's motions to dismiss. He cut one DMCA claim against SerpApi and the unjust enrichment and unfair competition claims. Other DMCA §1201 claims and a NY civil conspiracy claim survive. He also rejected SerpApi's argument that Reddit lacks standing because it holds only a non-exclusive license — [MediaPost, 3 Aug 2026](https://www.mediapost.com/publications/article/416950/reddit-can-proceed-with-scraping-claims-against-pe.html); [Law360](https://www.law360.com/articles/2508228/reddit-ai-data-scraping-case-mostly-survives-dismissal); [Mealey's](https://www.mealeys.com/mealeys/articles/2509418/judge-perplexity-serpapi-must-face-reddit-s-ai-scraping-claims)
- Reddit v. Anthropic: filed in SF Superior Court on 4 Jun 2025 and removed to federal court. Judge Thompson remanded it to state court on 28/30 Mar 2026, holding that the five state claims (contract, unjust enrichment, trespass to chattels, tortious interference, UCL §17200) are not preempted by copyright — [Crowell](https://www.crowell.com/en/insights/client-alerts/northern-district-of-california-court-holds-state-tort-and-contract-claims-not-preempted-by-federal-copyright-act-remands-reddit-v-anthropic-to-state-court); [Loeb](https://www.loeb.com/en/insights/publications/2026/04/reddit-inc-v-anthropic-pbc); [PPC Land](https://ppc.land/anthropic-loses-bid-to-keep-reddits-5-scraping-claims-in-federal-court/)

### Inferences
- From 31 Oct 2026 a new commercial product cannot get public Data API access at all. An existing registered app has until March 2027. After that, the only official route is a negotiated commercial license, which appears to be priced for AI labs.
- The surviving claims in the SerpApi case target fetching Reddit content through Google results. That puts the "find Reddit threads through a SERP API" route at legal risk, not only direct scraping. Storing just a link, title and snippet from a search engine is a lower-exposure pattern. This is my inference, not a court holding.
- Apify-style Reddit scrapers rely on .json or logged-out HTML. They face both technical breakage (unauthenticated .json was closed around June 2026) and the contract and tort theories Reddit is pursuing.

### Gaps
- I could not read Reddit's own r/redditdev post (fetch blocked), so the exact March 2027 day and wording are unverified.
- No public price for Reddit commercial data licensing or an enterprise Data API. The $12K/yr minimum is unconfirmed.
- Oxylabs' and AWMProxy's status in the SDNY case is unknown.
- No 2026 status for Pushshift.

## X: API tiers, pay-per-use, search limits, xAI x_search

### Takeaway
X's official docs now list pay-per-use pricing: $0.005 per post read and $0.010 per user read, capped at 3M post reads per month, with Enterprise above that. xAI's Grok API has an x_search tool that third parties report at $5 per 1,000 calls plus tokens. That is a cheaper, sanctioned way for an LLM to find relevant X posts.

### Cited Findings
- Official pricing:
  - Post read: $0.005 per resource returned.
  - User read: $0.010.
  - Post create: $0.015, or $0.200 with a URL.
  - Counts: Recent $0.005 per request, Counts: All $0.010 per request.
  - Pay-per-use is capped at 3M post reads per billing cycle; Enterprise beyond that via interest form.
  - Promo credits: $20 after first purchase, and the first auto-recharge is matched up to $50.
  - Source: [X docs: pricing](https://docs.x.com/x-api/getting-started/pricing)
- Billing is per post returned, so a 100-post search page costs about $0.50 — [Xpoz](https://www.xpoz.ai/blog/guides/understanding-twitter-api-pricing-tiers-and-alternatives/); [postproxy](https://postproxy.dev/blog/x-api-pricing-2026/)
- Reported history, from secondary sources only: the free tier closed to new developers on 6 Feb 2026, Basic ($200/mo) moved to pay-per-use after 1 Jun 2026, Pro followed in September, and rates changed in April 2026 — [bundle.social](https://bundle.social/blog/x-api-pricing-2026-costs-limits); [opentweet](https://opentweet.io/how-to/x-api-pay-per-use-explained)
- One guide says full-archive search needs an access upgrade or Enterprise from $42,000/mo. Not on the official page — [Outstand](https://www.outstand.so/blog/x-api-pricing)
- xAI x_search ("Search X posts, user profiles, and threads"): reported at $5 per 1K calls, the same as web_search, billed on top of tokens. An older source says $10 per 1K — [CometAPI](https://www.cometapi.com/grok-api-pricing-cost-guide/); [hyper.ai](https://hyper.ai/en/stories/e23af4a0a99474dea1e8f6505165686e)
- Scraped X alternatives cost about $0.15–0.40 per 1K tweets. ScrapeCreators has no X keyword search — [ScrapeCreators blog](https://scrapecreators.com/blog/best-twitter-scrapers)

### Inferences
- At $0.005 per post, 1,000 tracked keywords × 100 posts/day ≈ $500/day, so X's own API is expensive for broad listening. x_search ($0.005 per call that returns several posts, plus tokens) is likely 10–100x cheaper per useful result and is a licensed channel.
- Third-party X scrapers break X's terms. X has sued scrapers before (not researched here).

### Gaps
- Not verified on official pages: recent-search rate limits per 15 minutes, full-archive pricing, or the x_search price (xAI's pricing page was not fetched).

## LinkedIn: no post-search API, partner programs, Proxycurl, ProAPIs, alternatives

### Takeaway
LinkedIn has no official API to search or read other people's posts. Its APIs read only posts of Pages you administer, and the member post-read permission is reported closed. LinkedIn sues scrapers aggressively: Proxycurl was shut down after a 2025 suit, and ProAPIs was sued in October 2025. Realistic routes are search engines (Google site: searches, Exa people search) or scraping vendors, and the vendors carry the terms-of-service and legal risk.

### Cited Findings
- Community Management API: r_organization_social reads organization posts only when the user holds an admin-level Page role. Access needs an application and LinkedIn review — [Microsoft Learn: Posts API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares?view=li-lms-2025-03); [LinkedIn product catalog](https://developer.linkedin.com/product-catalog/marketing/community-management-api)
- r_member_social (read a member's own posts) is reported as a "closed permission" that LinkedIn is not accepting requests for. Third-party guide, not verified on LinkedIn's FAQ — [Upload-Post](https://www.upload-post.com/linkedin-api/)
- An EU DMA member data portability API exists, but covers only the member's own content — [Microsoft Learn: DMA posts](https://learn.microsoft.com/en-us/linkedin/dma/content/posts)
- Proxycurl: LinkedIn sued Nubela and founder Steven Goh (N.D. Cal., Jan 2025), alleging fake-account scraping including non-public data, breach of contract, fraud and CFAA. Proxycurl shut down on 4 Jul 2025, and judgment was entered on 25 Jul 2025 — [Nubela: Goodbye Proxycurl](https://nubela.co/blog/goodbye-proxycurl/); [ZoomInfo](https://pipeline.zoominfo.com/sales/proxycurl-review); [gtm-api](https://gtm-api.com/proxycurl-alternative/)
- ProAPIs: LinkedIn sued ProAPIs, Netswift and CEO Rahmat Alam (N.D. Cal., 2 Oct 2025), alleging millions of fake accounts used to scrape profiles, posts, reactions and comments. Customers reportedly paid up to $15K/month — [The Record](https://therecord.media/linkedin-sues-data-scraping-company); [SecurityAffairs](https://securityaffairs.com/183001/security/linkedin-sues-proapis-for-15k-month-linkedin-data-scraping-scheme.html); [complaint copy](https://chatgptiseatingtheworld.com/2025/10/05/linkedin-sues-proapis-inc-complaint/)
- Exa People Search launched 19 Dec 2025, covering 1B+ public profiles. It replaced the old `linkedin` category with `people` — [Exa changelog](https://docs.exa.ai/changelog). Reviewer estimate: about $0.88 per 1,000 profiles self-serve ($0.007/search + $0.001 per extra result) — [Crustdata review](https://crustdata.com/reviews/exa)
- Bright Data LinkedIn Scraper API: $1.50 per 1K records pay-as-you-go, $1.00 per 1K on the $1,999/mo tier, advertised "from $0.75/1K" — [Bright Data](https://brightdata.com/solutions/data-extraction/linkedin/post); [apiserpent](https://apiserpent.com/blog/brightdata-linkedin-pricing-explained)
- ScrapeCreators LinkedIn: 1 credit per profile, company or post call; $47 for 25K credits ($1.88 per 1K); no people search — [ScrapeCreators](https://scrapecreators.com/blog/best-linkedin-scrapers)

### Inferences
- LinkedIn's suits target logged-in, fake-account collection. Logged-out public data and search-engine snippets are lower risk, but vendors rarely say how they collect.

### Gaps
- No clear 2026 status of the ProAPIs case.
- Did not check the LinkedIn Partner Program or any LinkedIn listening partnership.

## Facebook and Instagram: CrowdTangle, Meta Content Library, Graph API

### Takeaway
No official route gives a commercial product keyword search over public Facebook or Instagram posts. CrowdTangle shut down on 14 Aug 2024. Its replacement, the Meta Content Library, is only for academic and not-for-profit researchers. The Graph API reads only Pages, the Groups API was removed in April 2024, and public post search was removed years ago.

### Cited Findings
- CrowdTangle was shut down in August 2024 and replaced by the Meta Content Library. Commercial entities, including for-profit newsrooms, are not eligible — [TechCrunch, 15 Aug 2024](https://techcrunch.com/2024/08/15/meta-shut-down-crowdtangle-a-tool-for-tracking-disinformation-heres-how-its-replacement-compares); [Axios](https://www.axios.com/2024/07/24/lawmakers-ask-meta-ceo-to-delay-shutting-down-crowdtangle)
- Meta Content Library eligibility and scope:
  - Applicants must be affiliated with an academic institution or a not-for-profit doing scientific or public-interest research.
  - Sanctioned jurisdictions are excluded.
  - No fees on Meta's Secure Research Environment; SOMAR Virtual Data Enclave is the approved third-party platform.
  - Facebook coverage: Pages, groups, events, public profiles that are verified or have 100+ followers.
  - Instagram coverage: business and creator accounts, plus personal accounts that are verified or have 100+ followers.
  - Threads (web tool) and WhatsApp Channels are also included.
  - Source: [Meta Transparency Center](https://transparency.meta.com/researchtools/meta-content-library)
- The European Commission said the Content Library does not meet DSA requirements — [TechCrunch](https://techcrunch.com/2024/08/15/meta-shut-down-crowdtangle-a-tool-for-tracking-disinformation-heres-how-its-replacement-compares)
- The 2018 platform update limited public content discovery to Page content and certain verified profiles, and deprecated Topic Search, Topic Feed and the Public Figure API — [Meta developers blog, Jul 2018](https://developers.facebook.com/blog/post/2018/07/02/a-platform-update/)
- The Groups API was deprecated in v19.0 and removed for all versions on 22 Apr 2024 — [Graph API v19.0 changelog](https://developers.facebook.com/docs/graph-api/changelog/version19.0/); [Techpoint](https://techpoint.africa/2024/02/06/meta-facebook-disrupts-scheduling)
- Reading public Page posts needs the Page Public Content Access feature, which requires app review — [Graph API post reference](https://developers.facebook.com/docs/graph-api/reference/post)

### Inferences
- For a small SaaS, Facebook listening means search-engine discovery of public Page and group URLs, or scraping vendors (ScrapeCreators and SociaVault list Facebook). The vendors break Meta's terms. Meta's litigation history against scrapers was not researched here.

### Gaps
- Instagram Graph API hashtag search limits (reported as 30 unique hashtags per week) were not verified in this pass.

## Third-party data vendors (prices and collection method)

### Takeaway
Vendors charge about $0.70–5 per 1K records. All of them scrape: they do not license data from the platforms. A buyer inherits the platform-terms risk, as Reddit's suit naming Oxylabs, a proxy and scraping vendor, shows.

### Cited Findings
- Apify Reddit actors:
  - ecclesiasteslabs: $1.00 per 1K, falling to $0.70 on Gold — [Apify](https://apify.com/ecclesiasteslabs/reddit-scraper)
  - Official apify/reddit-scraper: from $2.50 per 1K items plus a start fee — [Apify](https://apify.com/apify/reddit-scraper)
  - harshmaur: $2.00 per 1K — [Apify](https://apify.com/harshmaur/reddit-scraper)
  - comchat: $5 per 1K — [Apify](https://apify.com/comchat/reddit-api-scraper)
  - trudax: deprecated — [Apify](https://apify.com/trudax/reddit-scraper)
  - scrapeai Lite: headline $2.49 per 1K, about $4.00 per 1K in practice on the free plan — [use-apify](https://use-apify.com/docs/how-to-use-apify/scrape-reddit)
- Bright Data LinkedIn: $1.50 per 1K pay-as-you-go, down to $0.75 per 1K at enterprise volume — [apiserpent](https://apiserpent.com/blog/brightdata-linkedin-pricing-explained); [Firecrawl](https://www.firecrawl.dev/blog/bright-data-pricing)
- ScrapeCreators: 100 free credits, $47 for 25K credits ($1.88 per 1K). Covers TikTok, Instagram, YouTube, Facebook, X, Reddit, LinkedIn and others — [ScrapeCreators](https://scrapecreators.com/enterprise)
- SociaVault: 1 credit per request, $29 for 6,000 credits as a one-time pack. Covers Instagram, TikTok, X, YouTube, LinkedIn and Facebook; Reddit support unconfirmed — [G2](https://www.g2.com/products/sociavault/pricing); [SociaVault blog](https://sociavault.com/blog/sociavault-vs-ensembledata-comparison)
- Data365: no public prices. Sales form, 14-day trial — [Data365 pricing](https://data365.co/pricing)
- Oxylabs is a named defendant in Reddit's SDNY suit — [MediaPost](https://www.mediapost.com/publications/article/416950/reddit-can-proceed-with-scraping-claims-against-pe.html)

### Inferences
- The low per-record cost hides the risk: a Reddit or LinkedIn suit can end a vendor overnight, as Proxycurl's July 2025 shutdown shows, and the product built on it breaks.

### Gaps
- No RapidAPI wrapper prices collected.
- No Oxylabs or Bright Data Reddit prices.
- Data365 prices are not public.

## Search-engine and AI-search routes (Google SERP APIs, AI search) and their legal state

### Takeaway
Finding social posts through Google results (SerpApi, Serper, DataForSEO) or AI search APIs (Exa, x_search) is the most common workaround. Its legal footing is split. Google lost its DMCA suit against SerpApi on 20 Jul 2026, but Reddit's DMCA and conspiracy claims against SerpApi survived on 31 Jul 2026.

### Cited Findings
- Google v. SerpApi (N.D. Cal.): on 20 Jul 2026 Judge Gonzalez Rogers granted SerpApi's motion to dismiss Google's two DMCA claims. She held that SearchGuard is bot detection, not a copyright access control. She rejected SerpApi's standing argument, gave Google 21 days to amend claims tied to licensed Knowledge Panel images, and stayed discovery — [Search Engine Land](https://searchengineland.com/google-loses-key-dmca-claims-against-serpapi-in-scraping-lawsuit-483185); [PPC Land](https://ppc.land/google-loses-dmca-bid-to-treat-search-scraping-like-dvd-piracy/); [SerpApi blog (interested party)](https://serpapi.com/blog/google-v-serpapi-the-court-granted-our-motion-to-dismiss/)
- Reddit v. SerpApi et al. (SDNY) remains active, with most claims surviving the motion to dismiss — [MediaPost](https://www.mediapost.com/publications/article/416950/reddit-can-proceed-with-scraping-claims-against-pe.html)
- Perplexity says it does not train on Reddit; it summarizes and cites public discussions — [Yahoo/Reuters](https://www.yahoo.com/news/articles/reddit-sues-perplexity-over-alleged-111050496.html)

### Inferences
- Using a SERP API to find a Reddit, LinkedIn or Facebook URL and storing only the link, title and snippet is the lowest-exposure discovery route. The pending Reddit v. SerpApi case is the main open risk, and it targets the SERP vendor, not its customers.

### Gaps
- Serper and DataForSEO SERP prices were not collected here (see serp_apis.md in this folder).
- No ruling yet on whether SERP-API customers carry liability.
