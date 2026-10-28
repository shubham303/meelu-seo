import type {
  CannibalizedQuery,
  DuplicatePair,
  SeoSuggestion,
  SeoSuggestionPriority,
  SeoSuggestionState,
} from "@/app/(demo)/demo/dashboard/seo/types";
import { ORIGIN } from "./site";
import { ago, DAY } from "../rand";

const SITE_ID = "site_demo";

type SuggestionSeed = [string, string, string, string[], string | undefined, SeoSuggestionPriority, SeoSuggestionState, number];

const SUGGESTION_SEEDS: SuggestionSeed[] = [
  [
    "Pick one page for \"invoice template\"",
    "Make /templates/invoice the page for this search and link to it from /tools/invoice-generator with the words \"free invoice template\".",
    "Both pages show for \"invoice template\" in the last 28 days: /templates/invoice has 61% of impressions at position 7.2, /tools/invoice-generator has 39% at position 11.4. Neither is in the top 5.",
    ["/templates/invoice", "/tools/invoice-generator"],
    "invoice template",
    "p1",
    "open",
    2,
  ],
  [
    "Rewrite the title of the QuickBooks comparison",
    "Lead the title with \"QuickBooks alternative for freelancers\". The page ranks 6th for that search but its title only says \"Ledgerly vs QuickBooks\".",
    "\"quickbooks alternative for freelancers\": 2,140 impressions, 31 clicks, position 6.1 in the last 28 days. CTR 1.4% against 4.8% for the site's other position 5 to 7 searches.",
    ["/compare/quickbooks"],
    "quickbooks alternative for freelancers",
    "p1",
    "open",
    3,
  ],
  [
    "Link to the tax estimator from the tax feature page",
    "Add a link from /features/tax to /tools/tax-estimator. The tool gets 3 times the searches but no internal link points at it from the feature page.",
    "/tools/tax-estimator has 4 internal links and ranks 9th for \"self employed tax calculator\" (5,900 searches a month). /features/tax has 38 internal links.",
    ["/features/tax", "/tools/tax-estimator"],
    "self employed tax calculator",
    "p2",
    "open",
    5,
  ],
  [
    "Bring back or redirect the 2023 launch post",
    "The sitemap lists /blog/2023-launch-post but it answers 404. Redirect it to /changelog, or drop it from the sitemap.",
    "Crawl on the last run: 404. 3 pages still link to it, and Search Console reported 120 impressions for it last month.",
    ["/blog/2023-launch-post"],
    undefined,
    "p2",
    "approved",
    6,
  ],
  [
    "Add a page for \"freelance invoice reminder\"",
    "Write one page on chasing late invoices and point the late payment templates at it. No page on the site targets this search yet.",
    "\"freelance invoice reminder\": 1,300 searches a month, keyword difficulty 18. The site's late payment templates page shows at position 24.",
    ["/templates/late-payment-reminder"],
    "freelance invoice reminder",
    "p3",
    "done",
    9,
  ],
];

export const SUGGESTIONS: SeoSuggestion[] = SUGGESTION_SEEDS.map(
  ([title, suggestion, evidence, paths, keyword, priority, state, daysAgo], i) => ({
    id: `sug_${i + 1}`,
    siteId: SITE_ID,
    title,
    suggestion,
    evidence,
    urls: paths.map((p) => `${ORIGIN}${p}`),
    keyword,
    priority,
    state,
    createdAt: ago(daysAgo * DAY),
    updatedAt: ago(daysAgo * DAY),
  }),
);

type CompetingSeed = [string, string, number, number, number];
type QuerySeed = [string, number, CompetingSeed[]];

const QUERY_SEEDS: QuerySeed[] = [
  ["invoice template", 7.9, [
    ["/templates/invoice", "Free invoice template (PDF, Word, Google Docs)", 212, 9400, 7.2],
    ["/tools/invoice-generator", "Free invoice generator — Ledgerly", 98, 6010, 11.4],
  ]],
  ["freelance bookkeeping", 9.4, [
    ["/for/freelancers", "Ledgerly for freelancers", 140, 5200, 8.1],
    ["/", "Ledgerly — Bookkeeping for freelancers and small teams", 92, 4100, 10.9],
    ["/features/reports", "Reports your accountant will actually read — Ledgerly", 11, 960, 18.3],
  ]],
  ["expense report template", 6.3, [
    ["/templates/expense-report", "Expense report template", 120, 3800, 5.9],
    ["/features/expenses", "Expense tracking with receipts attached — Ledgerly", 34, 1900, 9.7],
  ]],
  ["quickbooks alternative", 10.2, [
    ["/compare/quickbooks", "Ledgerly vs QuickBooks: which suits a one-person business?", 61, 4300, 9.4],
    ["/compare/xero", "Ledgerly vs Xero", 18, 1700, 13.8],
  ]],
];

export const CANNIBALIZED: CannibalizedQuery[] = QUERY_SEEDS.map(([query, position, pages]) => {
  const clicks = pages.reduce((n, p) => n + p[2], 0);
  const impressions = pages.reduce((n, p) => n + p[3], 0);
  const top = Math.max(...pages.map((p) => p[3])) / impressions;
  return {
    query,
    clicks,
    impressions,
    position,
    split: pages.length,
    score: Math.round((1 - top) * impressions),
    pages: pages.map(([path, title, c, imp, pos]) => ({
      page: `${ORIGIN}${path}`,
      title,
      clicks: c,
      impressions: imp,
      position: pos,
      clickShare: clicks ? c / clicks : undefined,
      impressionShare: imp / impressions,
    })),
  };
}).sort((a, b) => b.score - a.score);

export const DUPLICATES: DuplicatePair[] = [
  {
    kind: "near",
    similarity: 0.94,
    titleSimilarity: 0.71,
    sameH1: false,
    a: { pageId: "pg_receipt", url: `${ORIGIN}/templates/receipt`, title: "Free receipt template", h1: "Free receipt template", wordCount: 640, inlinks: 9, canonical: "self" },
    b: { pageId: "pg_quote", url: `${ORIGIN}/templates/quote`, title: "Free quote template", h1: "Free quote template", wordCount: 655, inlinks: 7, canonical: "self" },
  },
];
