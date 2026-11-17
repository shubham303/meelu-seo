import type { Metadata } from "next";
import { PlanCards } from "@/components/pricing/plan-cards";
import {
  AI_SEARCH_QUESTION_MONTHLY_CREDITS,
  CONTACT_EMAIL,
  creditExamples,
  creditPackLabel,
  creditPacks,
  creditRollover,
  creditValue,
  formatCount,
  formatUsd,
  freePlan,
  largestPlan,
  paidPlans,
  plans,
  platformFee,
  websitesLabel,
} from "@/lib/plans";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";
import { softwareApplicationJson } from "@/lib/software-schema";

const cheapestPaid = paidPlans[0];
const websiteCounts = plans.map((p) => `${p.name} covers ${websitesLabel(p.maxWebsites)}`);
const websiteLimits = `${websiteCounts.slice(0, -1).join(", ")} and ${websiteCounts[websiteCounts.length - 1]}`;

const title = `Meelu pricing: free to start, paid plans from ${formatUsd(cheapestPaid.monthlyCents)} a month`;
const description = `Start free with no card, then pick ${paidPlans
  .map((p) => `${p.name} at ${formatUsd(p.monthlyCents)}`)
  .join(", ")} a month, or pay yearly. Every paid plan includes every desk, and plans differ only in websites, pages per website and monthly credits.`;

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: `${site.url}/pricing` },
  openGraph: pageOpenGraph({ title, description, url: `${site.url}/pricing`, type: "website" }),
};

const faqs = [
  {
    q: "What is on the Free plan?",
    a: `The Free plan needs no card. It covers ${websitesLabel(freePlan.maxWebsites)} with a technical SEO audit of up to ${formatCount(freePlan.pagesPerWebsite)} pages, and you can write your pages by hand in Meelu's editor. You also get 100 free credits once, so you can try chat, AI writing and every agent. When they run out, those wait for a paid plan.`,
  },
  {
    q: "What do the paid plans include?",
    a: "Every paid plan includes every desk. That means SEO, with its technical SEO, analytics, internal links, backlinks and content work, plus Local SEO, AI search and Social. The plans differ only in how many websites, pages per website and monthly credits you get, and the app hides anything outside your plan.",
  },
  {
    q: "What does pages per website mean?",
    a: "It is how many pages Meelu keeps and tracks for each of your websites. When a website reaches its limit, Meelu keeps checking the pages it already has, but it stops adding new ones.",
  },
  {
    q: "How many AI search questions can I track?",
    a: `There is no plan limit on tracked questions, so you can track as many as your credits allow. Each tracked question uses about ${AI_SEARCH_QUESTION_MONTHLY_CREDITS} credits a month, because Meelu checks it every week.`,
  },
  {
    q: "What does the monthly price pay for?",
    a: `${platformFee} The price of a paid plan also includes a monthly amount of credits.`,
  },
  {
    q: "What are credits?",
    a: `${creditValue} ${creditExamples}`,
  },
  {
    q: "What uses credits?",
    a: "Only work that calls an outside service uses credits. That includes chat questions, content drafts, background agents and AI search checks, and also keyword, search result and backlink lookups, web searches and the model that sorts your pages. Crawling, site checks and your Google data never use credits.",
  },
  {
    q: "Do unused credits carry over?",
    a: `Yes. ${creditRollover}`,
  },
  {
    q: "Can I buy more credits?",
    a: creditPacks,
  },
  {
    q: "What happens when I run out of credits?",
    a: "Everything that uses an outside service stops until you have credits again, so background agents pause and chat, drafts and lookups tell you that you have no credits left. Your plan adds more credits at the start of the next billing month, or you can upgrade or buy more credits right away.",
  },
  {
    q: "Which AI model does Meelu use?",
    a: "Meelu picks the model for you and runs every task through its own account, so you do not need an AI key. Model calls use your credits like any other outside service.",
  },
  {
    q: "What happens when I upgrade?",
    a: "The upgrade applies right away, and you pay the prorated difference for the rest of the current period. Meelu also adds the extra credits for the rest of the current month to your balance straight away.",
  },
  {
    q: "What happens when I downgrade or cancel?",
    a: "A downgrade applies at your next renewal, and you keep your current plan until then. When you cancel, your plan stays on until the end of the period you paid for, and then your account moves to Free. Neither one takes away credits you already have.",
  },
  {
    q: "How many websites can I add?",
    a: `${websiteLimits}. If you need more than ${formatCount(largestPlan.maxWebsites)}, email us at ${CONTACT_EMAIL}.`,
  },
];

const faqJson = JSON.stringify({
  "@context": "https://schema.org",
  "@type": "FAQPage",
  mainEntity: faqs.map((f) => ({
    "@type": "Question",
    name: f.q,
    acceptedAnswer: { "@type": "Answer", text: f.a },
  })),
});

export default function PricingPage() {
  return (
    <div>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: softwareApplicationJson }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: faqJson }} />
      <section className="relative overflow-hidden border-b border-edge">
        <div aria-hidden className="grain absolute inset-0" />
        <div
          aria-hidden
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(55% 45% at 50% 0%, var(--color-accent-soft), transparent 72%)",
          }}
        />
        <div className="relative mx-auto w-full max-w-4xl px-6 py-16 text-center sm:py-20">
          <h1 className="font-display text-4xl leading-[1.1] tracking-tight text-ink sm:text-5xl">
            Pricing
          </h1>
          <h2 className="mt-4 font-display text-2xl tracking-tight text-ink text-balance sm:text-3xl">
            Start free. Upgrade when you need more.
          </h2>
          <p className="mx-auto mt-5 max-w-2xl text-base text-sub text-pretty sm:text-lg">
            Every paid plan includes every desk, so you only choose how many websites, pages and
            credits you need. You can pay monthly or yearly.
          </p>
          <p className="mx-auto mt-3 max-w-2xl text-base text-ink text-pretty sm:text-lg">
            The Free plan needs no card and checks up to {formatCount(freePlan.pagesPerWebsite)} pages
            of your site for technical problems. You also get 100 free credits once to try every
            agent.
          </p>
        </div>
      </section>

      <section className="mx-auto w-full max-w-6xl px-6 py-16">
        <PlanCards />
        <p className="mt-6 text-center text-sm text-sub text-pretty">
          Need more than {formatCount(largestPlan.maxWebsites)} websites? Email us at{" "}
          <a
            href={`mailto:${CONTACT_EMAIL}`}
            className="text-ink underline underline-offset-4 hover:text-accent"
          >
            {CONTACT_EMAIL}
          </a>
          .
        </p>
      </section>

      <section className="border-t border-edge">
        <div className="mx-auto w-full max-w-4xl px-6 py-16">
          <h2 className="font-display text-2xl tracking-tight text-ink sm:text-3xl">
            How credits work
          </h2>
          <p className="mt-4 text-sub text-pretty">{platformFee}</p>
          <p className="mt-4 text-sub text-pretty">
            {creditValue} {creditExamples}
          </p>
          <p className="mt-4 text-sub text-pretty">{creditRollover}</p>
          <p className="mt-4 text-sub text-pretty">
            {creditPacks} You buy them from the Plan page in Settings.
          </p>
          <p className="mt-4 text-sub text-pretty">
            When your balance reaches zero, everything that uses an outside service stops until your
            plan adds more credits or you buy a pack of {creditPackLabel}.
          </p>
        </div>
      </section>

      <section className="border-t border-edge">
        <div className="mx-auto w-full max-w-4xl px-6 py-16">
          <p className="font-mono text-[11px] uppercase tracking-widest text-faint">
            Questions
          </p>
          <dl className="mt-6 space-y-6">
            {faqs.map((f) => (
              <div key={f.q}>
                <dt className="text-base text-ink">{f.q}</dt>
                <dd className="mt-2 text-sm text-sub text-pretty">{f.a}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>
    </div>
  );
}
