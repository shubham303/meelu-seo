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
    a: "Yes. Meelu crawls your site every day, up to 25,000 pages on the Pro plan, and loads your key pages the way Googlebot does, on a computer and on a phone. It then lists what stops Google and AI tools from reading your pages and explains how to fix each problem.",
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
            Get your business <span className="text-accent">found on Google.</span>
          </>
        }
        lead={
          <p>
            Meelu analyses your Google Search Console and Analytics data to understand how people find your website and
            identify opportunities to improve your search rankings. It crawls every page of your site, finds issues
            holding you back, and suggests what to fix or what content to create to attract more organic traffic and
            customers.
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
      <HowItWorks
        title="Connect once, then just decide."
        steps={[
          {
            title: "Add your website",
            body: "Sign in with Google and enter your website URL. Meelu starts analysing your website right away. Connect Google Search Console and Analytics to give Meelu access to your search performance and up to 16 months of historical data.",
          },
          {
            title: "AI agents find opportunities",
            body: "Meelu's SEO agents continuously analyse your website, search performance, keywords, and competitors to identify opportunities to improve your Google rankings. From technical issues to content gaps, they find what is holding your website back and where you can gain visibility.",
          },
          {
            title: "Review and take action",
            body: "Get clear, actionable recommendations backed by real data. Understand what needs improvement and why. Approve suggestions to work on them with Meelu, or dismiss the ones that aren't relevant to your business.",
          },
        ]}
      />
      <FeatureBlocks
        title="Everything you need to improve your Google rankings."
        lead="Meelu brings together specialised AI agents for technical SEO, keyword research, analytics, competitor analysis, internal linking, backlinks, and content creation. All working together to help your business get found on Google."
        items={[
          {
            icon: Target,
            title: "Find opportunities just outside page one",
            body: "Meelu identifies search queries where your website ranks just below Google's first page and suggests what you can do to improve your position and capture more traffic.",
          },
          {
            icon: MousePointerClick,
            title: "Turn impressions into clicks",
            body: "Some pages appear in Google search results but fail to attract clicks. Meelu identifies underperforming titles and meta descriptions and suggests improvements to increase your click-through rate.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
          {
            icon: Split,
            title: "Fix keyword cannibalisation",
            body: "When multiple pages compete for the same search query, they can hurt each other's rankings. Meelu identifies these pages and recommends how to make their targeting more effective.",
          },
          {
            icon: TrendingDown,
            title: "Recover declining traffic",
            body: "Meelu monitors your pages for significant drops in organic traffic, identifies when the decline started, and helps you investigate what went wrong.",
            tone: { bg: "#fef2f2", fg: "#b91c1c" },
          },
          {
            icon: Swords,
            title: "Discover competitor opportunities",
            body: "Meelu identifies your actual competitors in Google search and finds valuable keywords driving traffic to their websites that you haven't targeted yet.",
          },
          {
            icon: ChartLine,
            title: "Track the keywords that matter",
            body: "Choose the keywords most important to your business. Meelu tracks their search volumes and your Google rankings, helping you measure progress and spot new opportunities.",
            tone: { bg: "#ecfdf5", fg: "#047857" },
          },
          {
            icon: Link2,
            title: "Build a stronger internal linking structure",
            body: "Meelu finds orphan pages, poorly connected content, and pages buried deep in your website. It recommends relevant internal links and pillar pages to improve navigation and distribute link authority.",
            tone: { bg: "#f1f5f9", fg: "#334155" },
          },
          {
            icon: Network,
            title: "Find backlink opportunities",
            body: "Discover websites linking to your competitors but not to you. Meelu identifies potential link-building opportunities and can draft outreach emails for you to review.",
            tone: { bg: "#fffbeb", fg: "#b45309" },
          },
          {
            icon: PenLine,
            title: "Create content that ranks",
            body: "Work with Meelu to create SEO-focused content, from keyword selection and search intent to titles, meta descriptions, and complete website pages.",
            tone: { bg: "#fdf2f8", fg: "#be185d" },
          },
        ]}
      />
      <Spotlight
        tone="tint"
        eyebrow="Backed by real data"
        title="Recommendations you can understand and trust."
        lead={
          <p>
            Meelu doesn&rsquo;t make generic SEO recommendations. Every suggestion is backed by your website&rsquo;s
            actual search performance and data. See which search queries and pages are involved, understand the numbers
            behind each recommendation, and know why it matters before deciding what to do.
          </p>
        }
        points={[
          "Clicks, impressions, and rankings from Google Search Console",
          "Keyword search volumes and how hard each search is to rank for",
          "Dismissed recommendations stay dismissed. No repeated suggestions.",
        ]}
        visual={<SplitVisual />}
      />
      <Spotlight
        flip
        eyebrow="Technical SEO"
        title="Make sure Google can find and understand your website."
        lead={
          <p>
            Meelu crawls your website regularly, checking up to 25,000 pages on the Pro plan. It analyses how search
            engines access and render your pages on both desktop and mobile, identifying technical issues that could
            affect your visibility on Google.
          </p>
        }
        points={[
          "Issues categorised by severity so you know what to fix first",
          "Checks whether AI search crawlers can access and read your pages",
          "Export issues as CSV or send them directly to GitHub, Linear, or Jira",
          "Start free with every desk, up to 500 pages and 100 free credits",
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
        title="Understand what's driving your traffic and what's holding it back."
        lead={
          <p>
            Meelu brings together your Google Search Console and Google Analytics data, preserving your historical
            performance beyond Google&rsquo;s 16-month Search Console limit. It also tracks changes to your website pages
            and helps you understand how those changes affect your organic traffic and search performance.
          </p>
        }
        points={[
          "Every insight explains the data behind it and how confident Meelu is",
          "Automatically identifies broken tracking and unusual traffic drops",
          "Ask questions about your SEO performance and get charts directly in the chat",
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
        title="Turn missed search opportunities into content that ranks."
        lead={
          <p>
            When your website doesn&rsquo;t have a page that answers a relevant search query, Meelu helps you create
            one. It identifies the target keyword, recommends relevant internal links from your existing pages, and
            helps you write SEO-optimised content. Every time you make changes, Meelu checks the draft again and
            highlights what still needs attention.
          </p>
        }
        points={[
          "Export drafts to Webflow, Contentful, or WordPress.com",
          "Review, approve, or discard every change Meelu suggests",
          "You stay in control of publishing content to your website",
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
      <FinalCta
        title="Find your next easy win on Google."
        lead="Sign in, add your site and connect Search Console to see what Meelu finds."
      />
    </div>
  );
}
