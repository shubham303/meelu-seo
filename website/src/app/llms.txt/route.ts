import { listComparisons } from "@/lib/alternatives";
import { listPosts } from "@/lib/blog";
import { useCases } from "@/lib/use-cases";
import { site } from "@/lib/site";

const tools = [
  ["seo-audit", "SEO audit of any site"],
  ["broken-link-checker", "Find dead links and 404s"],
  ["keyword-clustering-tool", "Cluster keywords into pages by search intent, checked against Google's top 10"],
  ["readability-checker", "Readability score and hard sentences"],
  ["similarity-checker", "Compare two texts or URLs"],
  ["ai-content-detector", "Score text as human or AI-written, in the browser"],
  ["review-sentiment-analyzer", "Label reviews and rank complaints"],
];

export function GET() {
  const posts = listPosts()
    .map((post) => `- [${post.title}](${site.url}/blog/${post.slug}): ${post.metaDescription}`)
    .join("\n");

  const comparisons = listComparisons()
    .map((comparison) => `- [Meelu vs ${comparison.competitor}](${site.url}/alternatives/${comparison.slug}): ${comparison.summary}`)
    .join("\n");

  const body = `# ${site.name}

> ${site.description}

Meelu is in development. Meelu runs in the browser at ${site.appUrl}; nothing to install. Site data and third-party data lookups live on Meelu's server. Nothing changes on the user's site without their approval.

## How it works

The user signs in with Google (or email), adds a website and switches on the desks they want. Each desk has background agents that run per website on a days-based schedule Meelu sets (from every day to once a month, depending on the agent); the user never sets a frequency. A cheap check runs first, so an agent only uses an AI model when there is something new. Background agents only write suggestions, insights and drafts inside Meelu. A suggestion carries its evidence and has two actions: Fix now (Meelu works on it with the user in chat and asks before every change) and Discard. Analytics findings are insights on the Insights page, which the user can discuss with Meelu or mark useful. A Progress report tells the site's story: the headline number, what needs the user, and what changed on the site's pages as the crawl saw it.

## Desks

- SEO: searches just below page one, titles that get seen but not clicked, searches split across several pages, pages losing clicks, and searches competitors get traffic for that the site has no page about; Search Console next to keyword volumes, Google's top 10 and competitors
- Technical SEO: a daily crawl reads every page as Googlebot on desktop and mobile; the Site health page lists what holds each page back, rebuilt after each crawl
- Internal links: orphan and buried pages, unlinked mentions, links for new pages and money pages, the links the URL structure implies, links worth removing, and missing pillar pages, as suggestions the user adds
- Analytics: agents read Search Console, Google Analytics, page changes and social posts, and write insights in plain words; the user discusses them with Meelu in chat
- Backlinks: sites that link to the user's competitors and would likely link to the user, why they link, and the user's own backlinks; Meelu suggests, the user decides who to ask
- AI search: track questions people ask AI search, check whether a page answers each one and what ChatGPT, Claude and Google's AI Overview say and cite
- Local SEO: connect the user's own Google Business Profile; an agent drafts a reply for each new review, posted when the user approves it, or posted on its own only if the user switched on automatic replies for that location (off by default); another compares the profile with the website and saves suggestions with evidence; profile updates and posts go to Google only as approved; profile views, calls, directions and website clicks; a QR code that opens the review form
- Social: in chat, Meelu drafts text posts with the user and publishes only the text the user approved on their own X and LinkedIn accounts, tracks each post's engagement, and relates posts to the visits Google Analytics recorded from each platform; no background agents

Content is chat-driven too: Meelu writes web pages for the user's own site (title, H1, meta description, slug, target keyword, body), checked on every save. The user puts the page on the site, or uses Export to CMS to save it as a draft in Webflow, Contentful or WordPress.com.

## Integrations

Per website, through Composio: Gmail, Mailchimp and Kit (drafts only), Outlook (drafts, and sends a draft the user approved), Resend (sends only email the user approved), Webflow, Contentful and WordPress.com (draft pages; Webflow can also publish an item live when the user asks; WordPress.com saves draft blog posts on WordPress.com and Jetpack-connected sites), HubSpot, Attio and Pipedrive (adds the contacts the user approves), Notion and Google Docs (new pages), Reddit (publishes only a post or reply the user approved), X and LinkedIn (publish only the text post the user approved, from the Social page, and track it), Google Business Profile (changes the profile, replies to a review or publishes a post only as the user approved, from the Local page), GitHub Issues, Linear and Jira (files only the issues and comments the user approved, in the repository or project they picked). Google Search Console and Google Analytics 4 connect from the app.

## Pricing

- [Pricing](${site.url}/pricing): one plan on credits (1 credit = 1 US dollar). Websites are priced per day by how many the account has: $0.50 a day with one website (about $15 a month), $0.30 a day for each with 2 to 10, and $0.20 a day for each with 11 or more, charged once a day for all of them together; if the balance cannot cover a day, every website pauses until credits are added, and nothing is deleted. External data and AI services are charged per use at cost. A new account's first website is free for one day; the agent can also run on the user's own LLM key.

## Open source

- [meelu-analytics-mcp](https://github.com/shubham303/meelu-analytics-mcp): 45 deterministic analysis tools for any MCP-capable assistant (MIT)

## Free tools

All run without sign-up; most run entirely in the browser.

- [All tools](${site.url}/tools)
${tools.map(([slug, line]) => `- [${line}](${site.url}/tools/${slug})`).join("\n")}

## Use cases

${useCases.map((useCase) => `- [${useCase.name}](${site.url}/use-cases/${useCase.slug}): ${useCase.metaDescription}`).join("\n")}

## Comparisons

${comparisons}

## Blog

${posts}

## Contact

- [Contact](${site.url}/contact): who builds Meelu and how to reach them
- Email: ${site.email}
- RSS: ${site.url}/rss.xml

## Legal

- [Terms of service](${site.url}/terms): the terms covering the app, accounts and credits, the site and the free tools
- [Privacy policy](${site.url}/privacy): what the app and site collect, including Google Search Console and Analytics data, and how to delete it
`;

  return new Response(body, {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
