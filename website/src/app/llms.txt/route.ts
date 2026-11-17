import { listComparisons } from "@/lib/alternatives";
import {
  AGENT_RUN_CREDITS_MAX,
  AGENT_RUN_CREDITS_MIN,
  AI_SEARCH_QUESTION_MONTHLY_CREDITS,
  CHAT_QUESTION_CREDITS_MAX,
  CHAT_QUESTION_CREDITS_MIN,
  CONTACT_EMAIL,
  PAGE_DRAFT_CREDITS,
  CREDIT_CENTS,
  ROLLOVER_MONTHS,
  creditPackLabel,
  formatCount,
  formatUsd,
  largestPlan,
  freePlan,
  paidPlans,
  websitesLabel,
} from "@/lib/plans";
import { listPosts } from "@/lib/blog";
import { features } from "@/lib/features";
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

Meelu is in development, and the app is at ${site.appUrl}. Site data and third-party data lookups live on Meelu's server, and nothing changes on the user's site without their approval.

## How it works

The user signs in with Google (or email) and adds a website, and every desk in the user's plan starts switched on. The Free plan includes the technical SEO audit and lets the user write pages by hand, and each plan sets how many pages Meelu keeps and tracks per website.

Each desk has background agents that run for each website on a schedule Meelu sets, which ranges from every day to once a month depending on the agent. The user never sets a frequency. A cheap check runs first, so an agent only uses an AI model when there is something new, and background agents only write suggestions, insights and drafts inside Meelu.

A suggestion carries its evidence and has two actions. With Fix now, Meelu works on it with the user in chat and asks before every change; with Discard, it goes away. Analytics findings appear as insights on the Insights page, where the user can discuss them with Meelu or mark them useful. A Progress report tells the site's story, starting with the headline number, then what needs the user's attention and what changed on the site's pages as the crawl saw it.

## Desks

- SEO: finds searches just below page one, titles that people see but rarely click, searches split across several pages, pages losing clicks, and searches that bring competitors traffic but have no page on the site. It shows Search Console data next to keyword volumes, Google's top 10 and competitors.
- Technical SEO: a daily crawl reads every page the way Googlebot does on desktop and mobile. The Site health page lists what holds each page back and is rebuilt after each crawl.
- Internal links: suggests links for the user to add. It covers orphan and buried pages, unlinked mentions, links for new pages and money pages, the links the URL structure implies, links worth removing and missing pillar pages.
- Analytics: agents read Search Console, Google Analytics, page changes and social posts and write insights in plain words, which the user can discuss with Meelu in chat.
- Backlinks: finds sites that link to the user's competitors and would likely link to the user too, explains why they link and shows the user's own backlinks. Meelu suggests sites, and the user decides who to ask.
- AI search: tracks the questions people ask AI search, checks whether a page answers each one, and shows what ChatGPT, Claude and Google's AI Overview say and cite.
- Local SEO: connects the user's own Google Business Profile. One agent drafts a reply for each new review, which is posted when the user approves it, or on its own only if the user switched on automatic replies for that location (they are off by default). Another agent compares the profile with the website and saves suggestions with evidence. Profile updates and posts go to Google only as approved. The desk also shows profile views, calls, directions and website clicks, and makes a QR code that opens the review form.
- Social: in chat, Meelu drafts text posts with the user and publishes only the approved text on the user's own X and LinkedIn accounts. It tracks each post's engagement and relates posts to the visits Google Analytics recorded from each platform. This desk has no background agents.

Content is chat-driven too. Meelu writes web pages for the user's own site, each with a title, H1, meta description, slug, target keyword and body, and checks them on every save. The user puts the page on the site by hand, or uses Export to CMS to save it as a draft in Webflow, Contentful or WordPress.com.

## Integrations

Each website connects its own accounts through Composio, and Meelu only does what the user approved:

- Gmail, Mailchimp and Kit: drafts only.
- Outlook: drafts, and sends a draft the user approved.
- Resend: sends only email the user approved.
- Webflow, Contentful and WordPress.com: draft pages. Webflow can also publish an item live when the user asks, and WordPress.com saves draft blog posts on WordPress.com and Jetpack-connected sites.
- HubSpot, Attio and Pipedrive: adds the contacts the user approves.
- Notion and Google Docs: new pages.
- X, LinkedIn and Reddit: publish only the post the user approved, from a draft on the Social page, and track it.
- Google Business Profile: changes the profile, replies to a review or publishes a post only as the user approved, from the Local page.
- GitHub Issues, Linear and Jira: files only the issues and comments the user approved, in the repository or project they picked.

Google Search Console and Google Analytics 4 connect from the app.

## Pricing

- [Pricing](${site.url}/pricing): a Free plan and paid plans, billed monthly or yearly. Free costs nothing and covers ${websitesLabel(freePlan.maxWebsites)} and up to ${formatCount(freePlan.pagesPerWebsite)} pages, with no credits. ${paidPlans.map((p) => `${p.name} costs ${formatUsd(p.monthlyCents)} a month or ${formatUsd(p.yearlyCents)} a year and covers ${websitesLabel(p.maxWebsites)}, ${formatCount(p.pagesPerWebsite)} pages per website and ${formatCount(p.monthlyCredits)} credits a month.`).join(" ")}

Free needs no card and includes only the technical SEO audit and writing pages by hand in Meelu's editor. A new account also gets 100 free credits once. While they last, Free can use chat, the AI writer, every desk's background agents and SEO data lookups; when they run out, those wait for a paid plan, and credit packs are sold only on a paid plan. Every paid plan includes every desk, and the plans differ only in their limits. Only what the plan includes is visible in the app. The page limit is how many pages Meelu keeps and tracks for each website. When a website reaches it, Meelu keeps re-checking the pages it already has but stops adding new ones. There is no plan limit on tracked AI search questions, and each tracked question uses about ${AI_SEARCH_QUESTION_MONTHLY_CREDITS} credits a month.

The monthly price is the platform fee, which covers crawling, site checks, the Google Search Console and Analytics sync and the app itself, and none of that uses credits. Each paid plan also adds credits to a balance every billing month, yearly plans included. Credits pay only for the outside services Meelu uses for the user, which are AI models (for chat, drafts and background agents), web search, the page-sorting model and SEO data. One credit is ${formatUsd(CREDIT_CENTS)} of what the outside service charges. A background agent run uses about ${AGENT_RUN_CREDITS_MIN} to ${AGENT_RUN_CREDITS_MAX} credits, a chat question about ${CHAT_QUESTION_CREDITS_MIN} to ${CHAT_QUESTION_CREDITS_MAX}, a page draft about ${formatCount(PAGE_DRAFT_CREDITS)}, and one tracked AI search question about ${AI_SEARCH_QUESTION_MONTHLY_CREDITS} a month.

Unused plan credits carry over, up to ${ROLLOVER_MONTHS} months' worth of the plan's monthly credits. Credit packs (${creditPackLabel}) can be bought at any time, never expire and have no cap, and plan credits are spent first. When the balance reaches zero, everything that uses an outside service stops until the next monthly grant or a new pack. Meelu picks the AI model and runs every task through its own account, so there is no option to use the user's own AI key.

Upgrades apply right away with a prorated charge and add the extra credits for the rest of the month at once. Downgrades apply at renewal. Cancelling keeps the plan until the end of the paid period, and then the account moves to Free. Neither a downgrade nor a cancellation removes credits already on the balance. For more than ${formatCount(largestPlan.maxWebsites)} websites, contact ${CONTACT_EMAIL}.

## Open source

- [meelu-analytics-mcp](https://github.com/shubham303/meelu-analytics-mcp): 45 deterministic analysis tools for any MCP-capable assistant (MIT)

## Free tools

Every tool runs without sign-up, and most run entirely in the browser.

- [All tools](${site.url}/tools)
${tools.map(([slug, line]) => `- [${line}](${site.url}/tools/${slug})`).join("\n")}

## Feature pages

${features.map((feature) => `- [${feature.name}](${site.url}/${feature.slug}): ${feature.metaDescription}`).join("\n")}

## Comparisons

${comparisons}

## Blog

${posts}

## Contact

- Email: ${site.email}
- RSS: ${site.url}/rss.xml

## Legal

- [Terms of service](${site.url}/terms): the terms covering the app, accounts and plans, the site and the free tools
- [Privacy policy](${site.url}/privacy): what the app and site collect, including Google Search Console and Analytics data, and how to delete it
`;

  return new Response(body, {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
