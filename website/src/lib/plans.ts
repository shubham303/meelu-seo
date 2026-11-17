export type PlanKey = "free" | "starter" | "growth" | "pro";

export type BillingPeriod = "monthly" | "yearly";

export type Plan = {
  key: PlanKey;
  name: string;
  summary: string;
  monthlyCents: number;
  yearlyCents: number;
  maxWebsites: number;
  pagesPerWebsite: number;
  monthlyCredits: number;
  includes: string[];
};

const everyDesk = [
  "SEO, with technical SEO, analytics, internal links, backlinks and content",
  "Local SEO for your Google Business Profile",
  "AI search checks in ChatGPT, Claude and Google's AI Overview",
  "Social posts on X, LinkedIn and Reddit",
];

export const plans: Plan[] = [
  {
    key: "free",
    name: "Free",
    summary: "Check one website for technical problems, write pages by hand, and try every agent with 100 free credits.",
    monthlyCents: 0,
    yearlyCents: 0,
    maxWebsites: 1,
    pagesPerWebsite: 1000,
    monthlyCredits: 0,
    includes: ["Technical SEO audit", "Write pages by hand", "100 free credits once to try every agent"],
  },
  {
    key: "starter",
    name: "Starter",
    summary: "Every desk for a founder with one website.",
    monthlyCents: 3900,
    yearlyCents: 39000,
    maxWebsites: 1,
    pagesPerWebsite: 5000,
    monthlyCredits: 2000,
    includes: everyDesk,
  },
  {
    key: "growth",
    name: "Growth",
    summary: "Every desk for a few websites, with more pages and more credits.",
    monthlyCents: 9900,
    yearlyCents: 99000,
    maxWebsites: 3,
    pagesPerWebsite: 10000,
    monthlyCredits: 6250,
    includes: everyDesk,
  },
  {
    key: "pro",
    name: "Pro",
    summary: "Every desk for a team that looks after several websites.",
    monthlyCents: 19900,
    yearlyCents: 199000,
    maxWebsites: 10,
    pagesPerWebsite: 25000,
    monthlyCredits: 12500,
    includes: everyDesk,
  },
];

export const CONTACT_EMAIL = "hello@meelu.tech";

export const CREDIT_CENTS = 1;

export const ROLLOVER_MONTHS = 3;

const CREDIT_PACK_CREDITS = 500;

const CREDIT_PACK_CENTS = 500;

export const PAGE_DRAFT_CREDITS = 10;

export const CHAT_QUESTION_CREDITS_MIN = 1;

export const CHAT_QUESTION_CREDITS_MAX = 5;

export const AGENT_RUN_CREDITS_MIN = 1;

export const AGENT_RUN_CREDITS_MAX = 5;

export const AI_SEARCH_QUESTION_MONTHLY_CREDITS = 30;

function getPlan(key: PlanKey): Plan {
  const plan = plans.find((p) => p.key === key);
  if (!plan) throw new Error(`Unknown plan ${key}`);
  return plan;
}

export const freePlan = getPlan("free");

export const paidPlans = plans.filter((p) => p.monthlyCents > 0);

export const largestPlan = plans[plans.length - 1];

export function planPriceCents(plan: Plan, period: BillingPeriod): number {
  return period === "yearly" ? plan.yearlyCents : plan.monthlyCents;
}

export function formatUsd(cents: number): string {
  const dollars = cents / 100;
  return `$${Number.isInteger(dollars) ? dollars.toLocaleString("en-US") : dollars.toFixed(2)}`;
}

export function formatCount(value: number): string {
  return value.toLocaleString("en-US");
}

export function websitesLabel(count: number): string {
  return `${formatCount(count)} ${count === 1 ? "website" : "websites"}`;
}

export function rolloverCredits(plan: Plan): number {
  return plan.monthlyCredits * ROLLOVER_MONTHS;
}

export const creditPackLabel = `${formatCount(CREDIT_PACK_CREDITS)} credits for ${formatUsd(CREDIT_PACK_CENTS)}`;

export const platformFee =
  "Your monthly price pays for the platform, which means crawling your site, checking its pages, syncing your Google Search Console and Analytics data, and the app itself. None of that ever uses credits.";

export const creditValue = `Each paid plan also includes credits, which pay for the outside services Meelu uses for you: AI models, web search and SEO data. One credit is ${formatUsd(CREDIT_CENTS)} of what that service charges.`;

export const creditExamples = `As a rough guide, a background agent run uses about ${AGENT_RUN_CREDITS_MIN} to ${AGENT_RUN_CREDITS_MAX} credits, a chat question about ${CHAT_QUESTION_CREDITS_MIN} to ${CHAT_QUESTION_CREDITS_MAX}, and a page draft about ${PAGE_DRAFT_CREDITS}. Tracking one AI search question uses about ${AI_SEARCH_QUESTION_MONTHLY_CREDITS} credits a month.`;

export const creditRollover = `Your plan adds its credits to your balance at the start of every billing month, and yearly plans add them every month too. Unused plan credits carry over, up to three months' worth.`;

export const creditPacks = `On a paid plan, you can buy more credits at any time, at ${creditPackLabel}. Credits you buy never expire, and Meelu spends your plan credits first.`;
