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

## Desks

- Technical SEO: crawl the site, find broken, orphaned and buried pages, missing tags and pages that render differently on mobile
- Internal links: suggest links between the site's pages and pillar pages that tie a topic together, for the user to add
- SEO: Search Console and Google Analytics next to keyword volumes, Google's top 10 and competitors; keyword clusters with one page per search
- Backlinks: sites that link to the user's competitors, or to any domain the user checks, but not to them, why they link, and the user's own backlinks; Meelu suggests, the user decides who to ask
- Social: publish the text posts the user approved on their own X and LinkedIn accounts, track each post's engagement (on X: impressions, likes, replies and reposts; on LinkedIn: reactions), and relate posts to the visits Google Analytics recorded from each platform
- Local SEO: connect the user's own Google Business Profile; compare it with the website and the user's social accounts (name, address, phone, hours, categories, services, social handles) and save suggestions with evidence; suggest services from the profile's search terms, Search Console and keyword research; read reviews, save reply drafts and post replies the user approved; update the profile and publish profile posts only with the change the user approved; profile views, calls, directions and website clicks; a QR code that opens the review form
- GEO: track questions people ask AI search, check whether a page answers each one and what ChatGPT, Claude and Google's AI Overview say and cite
- Content: write web pages for the user's own site (title, H1, meta description, slug, target keyword, body), checked on every save
- Analytics and Reports: ask questions about Search Console and Analytics data, answered with charts and evidence, and keep the ones that matter

## Integrations

Per website, through Composio: Gmail, Mailchimp and Kit (drafts only), Outlook (drafts, and sends a draft the user approved), Resend (sends only email the user approved), Webflow, Contentful and WordPress.com (draft pages; Webflow can also publish an item live when the user asks; WordPress.com saves draft blog posts on WordPress.com and Jetpack-connected sites), HubSpot, Attio and Pipedrive (adds the contacts the user approves), Notion and Google Docs (new pages), Reddit (publishes only a post or reply the user approved), X and LinkedIn (publish only the text post the user approved, from the Social desk, and track it), Google Business Profile (changes the profile, replies to a review or publishes a post only as the user approved, from the Local SEO desk), GitHub Issues, Linear and Jira (files only the issues and comments the user approved, in the repository or project they picked). Google Search Console and Google Analytics 4 connect from the app.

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
