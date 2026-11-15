import type { Metadata } from "next";
import { ChartLine, Link2, MousePointerClick, Network, PenLine, Split, Swords, Target, TrendingDown } from "lucide-react";
import { AnalyticsDemo } from "@/components/feature/demos/analytics";
import { SeoDemo } from "@/components/feature/demos/seo";
import { TechnicalDemo } from "@/components/feature/demos/technical";
import {
  ControlSection,
  FeatureBlocks,
  FeatureFaq,
  FeatureHero,
  FeatureSchema,
  FinalCta,
  HowItWorks,
  MockCard,
  PartOfMeelu,
  ProblemSection,
  Spotlight,
  TrustLine,
  featureMetadata,
} from "@/components/feature/sections";
import { site } from "@/lib/site";

export const metadata: Metadata = featureMetadata("seo");

const faqs = [
  {
    q: "What is an AI SEO agent?",
    a: "An AI SEO agent is software that watches your search data on its own and tells you what to do next. Meelu's agents run on a schedule and write suggestions that show the numbers behind them, so you can approve or discard each one.",
  },
  {
    q: "Do I need Search Console?",
    a: "You need it for most ranking suggestions, because that is where Meelu reads your searches, clicks and positions. The site check and internal links work from your website alone, and backlinks only need the competitors you add.",
  },
  {
    q: "Does Meelu do technical SEO?",
    a: "Yes. Meelu crawls up to 10,000 pages of your site every day and loads your key pages the way Googlebot does, on a computer and on a phone. It then lists what stops Google and AI tools from reading your pages and explains how to fix each problem.",
  },
  {
    q: "What is a striking-distance keyword?",
    a: "It is a search where your page ranks just below Google's first page, so a small change can often move it up. Meelu lists these searches and explains why each one is stuck where it is.",
  },
  {
    q: "What is keyword cannibalization?",
    a: "Keyword cannibalization happens when several of your pages compete for the same search, so Google splits the clicks and none of them ranks well. Meelu names the search and explains what each page adds, and you decide what to do with them.",
  },
  {
    q: "How does Meelu keep data past 16 months?",
    a: "The first sync brings in 16 months of Search Console and Analytics data, which is the most Google keeps. After that, Meelu adds every new day and never deletes the old ones, so your history keeps growing.",
  },
  {
    q: "Will Meelu rewrite my pages?",
    a: "No. Meelu suggests and you decide. When you click Fix now, Meelu works on the change with you in chat and asks before it saves anything. You then put the change on your site yourself.",
  },
];

function SplitVisual() {
  const pages = [
    ["/blog/invoice-templates", "#9", "Free templates to download"],
    ["/invoice-templates", "#14", "The product page for templates"],
    ["/blog/freelance-invoice", "#17", "A guide for freelancers"],
  ];
  return (
    <MockCard>
      <div className="mb-2.5 flex flex-wrap gap-2">
        <span className="rounded-full bg-accent-soft px-3 py-[3px] text-[13px] font-semibold text-accent-hi">Split search</span>
        <span className="rounded-full bg-[#fffbeb] px-3 py-[3px] text-[13px] font-semibold text-warn">Medium impact</span>
      </div>
      <h3 className="mb-1.5 font-display text-[21px] font-bold leading-snug">Three pages split &ldquo;invoice template&rdquo;</h3>
      <p className="mb-4 text-sub">
        Google shows a different one of these pages each week, and none of them reaches the top five. One main page
        could hold the search instead.
      </p>
      <div className="mb-4 flex flex-col gap-2">
        {pages.map(([path, pos, adds]) => (
          <div key={path} className="flex items-center gap-3 rounded-xl border border-edge bg-bg px-3 py-2.5 text-sm">
            <span className="w-9 flex-none font-bold text-warn">{pos}</span>
            <div className="min-w-0">
              <div className="truncate font-semibold">{path}</div>
              <div className="text-faint">{adds}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="flex flex-wrap gap-2">
        <span className="inline-flex min-h-[42px] items-center rounded-xl bg-accent px-5 font-semibold text-white">Fix now</span>
        <span className="inline-flex min-h-[42px] items-center rounded-xl border border-edge2 px-5 font-semibold">Discard</span>
      </div>
    </MockCard>
  );
}

function ContentVisual() {
  const fields = [
    ["Title", "Invoice App for Freelancers: Send Invoices in Minutes", "54 / 60"],
    ["H1", "The invoice app built for freelancers", ""],
    ["Meta description", "Create, send and track invoices from one place. Made for freelancers who bill by the hour.", "96 / 160"],
    ["Slug", "/invoice-app-for-freelancers", ""],
    ["Target keyword", "invoice app for freelancers", ""],
  ];
  return (
    <MockCard>
      <div className="mb-4 flex items-center justify-between gap-3">
        <b className="font-display text-lg">New page draft</b>
        <span className="rounded-full bg-[#fffbeb] px-2.5 py-0.5 text-xs font-bold text-warn">2 things to look at</span>
      </div>
      <div className="flex flex-col gap-2.5">
        {fields.map(([label, value, count]) => (
          <div key={label} className="rounded-xl border border-edge bg-bg px-3.5 py-2.5">
            <div className="mb-0.5 flex justify-between text-xs font-semibold uppercase tracking-[.06em] text-faint">
              {label}
              {count ? <span className="normal-case tracking-normal">{count}</span> : null}
            </div>
            <div className="text-[15px] text-ink">{value}</div>
          </div>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        <span className="inline-flex min-h-[42px] items-center rounded-xl bg-accent px-5 font-semibold text-white">Export to CMS</span>
        <span className="inline-flex min-h-[42px] items-center rounded-xl border border-edge2 px-5 font-semibold">Keep editing</span>
      </div>
    </MockCard>
  );
}

export default function SeoPage() {
  return (
    <div className="overflow-hidden bg-white text-ink">
      <FeatureSchema slug="seo" faqs={faqs} />
      <FeatureHero
        badge="AI SEO agent for rankings, site health and analytics"
        title={
          <>
            Win the searches you <span className="text-accent">almost rank for.</span>
          </>
        }
        lead={
          <p>
            Meelu reads your Search Console and Google Analytics data every day, and it checks every page of your site
            the way Googlebot sees it. Then it suggests what to fix or write and explains why, so you can decide what
            happens next.
          </p>
        }
        points={[
          "Real numbers from your own Google data",
          "Every suggestion shows the proof behind it",
          "Nothing changes on your site unless you change it",
        ]}
        demo={<SeoDemo />}
      />
      <TrustLine
        apps={[
          { name: "Search Console", icon: "googlesearchconsole" },
          { name: "Google Analytics", icon: "googleanalytics" },
          { name: "Webflow", icon: "webflow" },
          { name: "WordPress.com", icon: "wordpress" },
          { name: "Contentful", icon: "contentful" },
        ]}
      />
      <ProblemSection
        title="SEO tools give you data, but not a next step."
        problems={[
          {
            title: "Too many reports",
            body: "Rank trackers and audits produce long lists, and you are still left to work out what matters this week.",
          },
          {
            title: "Easy wins hide in Search Console",
            body: "Searches stuck on page two and titles that rarely get clicked are already in your data, but they are hard to spot by hand.",
          },
          {
            title: "Your pages compete with each other",
            body: "When two of your pages go after the same search, neither ranks well, and you usually notice only after traffic drops.",
          },
        ]}
      />
      <HowItWorks
        title="Connect once, then just decide."
        steps={[
          {
            title: "Add your site",
            body: "Sign in with Google and type your address, and Meelu starts reading your site right away. Connect Search Console and Analytics to bring in 16 months of history.",
          },
          {
            title: "Agents look for openings",
            body: "Every few days, Meelu's SEO agents compare your searches, pages, keyword volumes and competitors, and they only speak up when they find something new.",
          },
          {
            title: "You pick what to do",
            body: "Each suggestion names the pages and the numbers behind it. Click Fix now to work on it with Meelu, or discard it if it does not fit.",
          },
        ]}
      />
      <FeatureBlocks
        title="One SEO agent for every part of ranking."
        lead="Site health, analytics, internal links, backlinks and content writing are all part of the same agent."
        items={[
          {
            icon: Target,
            title: "Searches close to page one",
            body: "Meelu finds searches where you sit just below Google's first page and explains what would move each one up.",
          },
          {
            icon: MousePointerClick,
            title: "Titles nobody clicks",
            body: "When a page shows near the top of Google but rarely gets clicked, Meelu points at the title and suggests a better one.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
          {
            icon: Split,
            title: "Split searches",
            body: "When several of your pages chase one search, which is called keyword cannibalization, Meelu names the search and what each page adds.",
          },
          {
            icon: TrendingDown,
            title: "Fading pages",
            body: "Meelu spots pages that have lost a large share of their clicks and shows you when the drop started.",
            tone: { bg: "#fef2f2", fg: "#b91c1c" },
          },
          {
            icon: Swords,
            title: "Competitors and their gaps",
            body: "Meelu finds the sites you really compete with on Google and lists the searches that bring them traffic where you have no page.",
          },
          {
            icon: ChartLine,
            title: "Keyword volumes",
            body: "Star the searches you care about, and Meelu tracks how often people search for them next to your own position.",
            tone: { bg: "#ecfdf5", fg: "#047857" },
          },
          {
            icon: Link2,
            title: "Internal links",
            body: "Meelu finds pages that nothing links to or that sit too deep in your site, and it suggests the links and pillar pages to add.",
            tone: { bg: "#f1f5f9", fg: "#334155" },
          },
          {
            icon: Network,
            title: "Backlinks",
            body: "Meelu finds sites that link to your competitors but not to you, and it can draft the email while you decide who to ask.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
          {
            icon: PenLine,
            title: "Content writing",
            body: "Meelu writes new pages for your site with you, from the title and meta description to the target keyword and the body text.",
            tone: { bg: "#fdf2f8", fg: "#be185d" },
          },
        ]}
      />
      <Spotlight
        tone="tint"
        eyebrow="Suggestions with proof"
        title="Suggestions you can check in a minute."
        lead={
          <p>
            Each suggestion names the search, the pages involved and the numbers from your own Google data. It also
            explains why the change matters, so you can judge it quickly.
          </p>
        }
        points={[
          "Search Console clicks and positions",
          "Keyword volumes and Google's top 10 results",
          "A discarded idea never comes back",
        ]}
        visual={<SplitVisual />}
      />
      <Spotlight
        flip
        eyebrow="Technical SEO"
        title="See your site the way Googlebot sees it."
        lead={
          <p>
            Meelu crawls up to 10,000 pages of your site every day and loads your key pages the way Googlebot does, on
            a computer and on a phone. It flags problems such as text that only appears after JavaScript runs or
            crawlers that are blocked, and it explains how to fix each one.
          </p>
        }
        points={[
          "Problems sorted into serious, worth fixing and minor",
          "A check that AI crawlers can read your pages",
          "A CSV for your developer, or an issue in GitHub, Linear or Jira",
          "Start with a free technical check of up to 1,000 pages",
        ]}
        visual={
          <div className="flex justify-center">
            <TechnicalDemo restFinal />
          </div>
        }
      />
      <Spotlight
        tone="tint"
        eyebrow="SEO analytics"
        title="Know what changed in your traffic, and why."
        lead={
          <p>
            Meelu keeps your Search Console and Google Analytics history beyond Google&rsquo;s 16 months, and it saves
            every version of your pages. When a page changes, Meelu checks whether the change helped or hurt your
            clicks and visits and explains what it found in plain words.
          </p>
        }
        points={[
          "Each insight says how Meelu found it and how sure it is",
          "Broken tracking and normal weekly dips are spotted for you",
          "Any chart you ask for, drawn right in the chat",
        ]}
        visual={
          <div className="flex justify-center">
            <AnalyticsDemo restFinal />
          </div>
        }
      />
      <Spotlight
        flip
        eyebrow="Content writing"
        title="From a missing page to a ready draft."
        lead={
          <p>
            When none of your pages answers a search, Meelu helps you write one and picks the target keyword and
            internal links from your own pages. The checks run again every time you save, so you always know what
            still needs work.
          </p>
        }
        points={[
          "Export the draft to Webflow, Contentful or WordPress.com",
          "Keep or discard every change Meelu proposes",
          "You put the page on your site yourself",
        ]}
        visual={<ContentVisual />}
      />
      <ControlSection
        lead="Meelu does the looking and explains what it found, but every decision stays with you."
        does={[
          "Reads your Search Console and Analytics data every day",
          "Crawls your site daily and checks it as Googlebot",
          "Finds searches, titles, pages and competitor gaps worth your time",
          "Explains each suggestion with its numbers",
          "Works on a fix with you in chat when you click Fix now",
        ]}
        doesNot={[
          "Rewrite, merge or redirect your pages on its own",
          "Change your site or your code",
          "Publish pages without you",
          "Send outreach emails for you",
          "Promise a ranking",
        ]}
      />
      <FeatureFaq faqs={faqs} docsHref={`${site.docsUrl}/search`} />
      <PartOfMeelu current="seo" />
      <FinalCta
        title="Find your next easy win on Google."
        lead="Sign in, add your site and connect Search Console to see what Meelu finds."
      />
    </div>
  );
}
