import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  ArrowUp,
  ChartColumn,
  ChartLine,
  Check,
  Database,
  ChevronDown,
  ChevronRight,
  FileText,
  FileSearch,
  House,
  Lightbulb,
  Link2,
  MapPin,
  Megaphone,
  MessagesSquare,
  NotebookPen,
  RotateCcw,
  Search,
  Sparkles,
  TriangleAlert,
  Wrench,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { signUpUrl } from "@/components/get-started";
import { HeroShowcase } from "@/components/hero-showcase";
import { Logo } from "@/components/logo";
import { site } from "@/lib/site";

export const metadata: Metadata = {
  alternates: { canonical: site.url },
};

const organizationSchema = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": `${site.url}/#organization`,
      name: site.name,
      url: site.url,
      logo: {
        "@type": "ImageObject",
        url: `${site.url}/meelu-logo.png`,
        width: 558,
        height: 144,
      },
      image: `${site.url}/meelu-mark.png`,
      email: site.email,
      sameAs: [site.twitter],
      founder: { "@type": "Person", name: site.author.name, url: site.author.url },
    },
    {
      "@type": "WebSite",
      "@id": `${site.url}/#website`,
      name: site.name,
      url: site.url,
      description: site.description,
      publisher: { "@id": `${site.url}/#organization` },
    },
  ],
};

const deskNav: { label: string; icon: LucideIcon; active?: boolean }[] = [
  { label: "Overview", icon: House, active: true },
  { label: "Technical SEO", icon: Wrench },
  { label: "SEO", icon: Search },
  { label: "Backlinks", icon: Link2 },
  { label: "Social", icon: Megaphone },
  { label: "Local SEO", icon: MapPin },
  { label: "GEO", icon: Sparkles },
  { label: "Content", icon: FileText },
  { label: "Analytics", icon: ChartColumn },
  { label: "Reports", icon: ChartLine },
  { label: "Notes", icon: NotebookPen },
];

const metrics = [
  { label: "Clicks", value: "12.4K", change: "+16%", good: true },
  { label: "Impressions", value: "320.8K", change: "+22%", good: true },
  { label: "Avg. position", value: "24.6", change: "−3.1", good: false },
  { label: "Pages crawled", value: "1,248", change: "+4%", good: true },
];

const opportunities: { label: string; icon: LucideIcon; tone: string }[] = [
  { label: "8 queries close to page one", icon: Search, tone: "text-accent bg-accent-soft" },
  { label: "3 technical issues to fix", icon: TriangleAlert, tone: "text-warn bg-warn/10" },
  { label: "5 content ideas", icon: Lightbulb, tone: "text-good bg-good/10" },
];

const features: { title: string; body: string; icon: LucideIcon }[] = [
  {
    title: "AI agent (chat)",
    body: "Ask questions about your website, get insights from your data and turn ideas into action you approve.",
    icon: MessagesSquare,
  },
  {
    title: "SEO",
    body: "Find keyword opportunities, see who outranks you and fix the technical issues a crawl finds.",
    icon: Search,
  },
  {
    title: "AI search visibility",
    body: "See how your website shows up in ChatGPT, Claude and Google's AI Overview, and who they cite instead.",
    icon: Sparkles,
  },
  {
    title: "Content",
    body: "Research, plan and write pages for your own site, based on your pages and your search data.",
    icon: FileText,
  },
  {
    title: "Website analytics",
    body: "Explore your Search Console and GA4 data, find trends and see what each change did.",
    icon: ChartColumn,
  },
];

type Brand = { name: string; color: string };

const stack: { title: string; examples: string; items: Brand[] }[] = [
  {
    title: "CMS",
    examples: "Webflow, WordPress.com, Contentful",
    items: [
      { name: "Webflow", color: "#146EF5" },
      { name: "WordPress.com", color: "#3858E9" },
      { name: "Contentful", color: "#2478CC" },
    ],
  },
  {
    title: "Email",
    examples: "Gmail, Outlook, Mailchimp, Kit, Resend",
    items: [
      { name: "Gmail", color: "#EA4335" },
      { name: "Mailchimp", color: "#B8860B" },
      { name: "Resend", color: "#1f2d3d" },
    ],
  },
  {
    title: "Social",
    examples: "X, LinkedIn, Reddit",
    items: [
      { name: "X", color: "#14171A" },
      { name: "LinkedIn", color: "#0A66C2" },
      { name: "Reddit", color: "#FF4500" },
    ],
  },
];

const steps = [
  {
    title: "Add your website",
    body: "Meelu crawls it and connects your Search Console and GA4.",
  },
  {
    title: "Find opportunities",
    body: "Meelu reads your pages and data to find what needs attention.",
  },
  {
    title: "Decide what to do",
    body: "Each suggestion shows its evidence. You approve, edit or reject it.",
  },
  {
    title: "Measure the impact",
    body: "Meelu compares your data before and after each change and pulls out what worked.",
  },
];

const differences = [
  "Built to grow a website, not to chat",
  "Works with your real pages and search data",
  "Every suggestion shows the evidence behind it",
  "Nothing changes on your site unless you approve it",
];

const agentSteps: { label: string; icon: LucideIcon }[] = [
  { label: "Compared Search Console clicks, last 28 days vs the 28 before", icon: Database },
  { label: "Read the 3 pages that lost the most", icon: FileSearch },
  { label: "Checked what changed on each page since the last crawl", icon: ChartLine },
];

const lostPages = [
  { page: "/pricing", change: "−412", why: "Title changed on Oct 2" },
  { page: "/blog/invoice-template", change: "−268", why: "Moved from position 4 to 9" },
  { page: "/features/reports", change: "−131", why: "Internal links removed" },
];

function trafficPath(points: number[], width: number, height: number, scale?: number) {
  const step = width / (points.length - 1);
  const max = scale ?? Math.max(...points);
  const coords = points.map((p, i) => [i * step, height - (p / max) * height * 0.9]);
  const line = coords.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  return { line, area: `${line} L${width},${height} L0,${height} Z` };
}

const traffic = trafficPath(
  [4.2, 3.6, 5.1, 4.4, 6.8, 7.9, 6.9, 8.3, 7.6, 10.4, 9.1, 11.8, 12.6, 11.2, 13.9, 15.2],
  300,
  110,
);

function BrandTile({ brand }: { brand: Brand }) {
  return (
    <span
      title={brand.name}
      className="grid size-12 place-items-center rounded-xl border border-edge bg-panel shadow-[0_6px_14px_-10px_rgba(31,45,61,0.4)]"
    >
      <span
        aria-hidden
        className="grid size-7 place-items-center rounded-md text-sm font-semibold text-white"
        style={{ background: brand.color }}
      >
        {brand.name[0]}
      </span>
      <span className="sr-only">{brand.name}</span>
    </span>
  );
}

const linkedPosts = [
  { page: "/blog/invoice-template", before: 412, after: 588 },
  { page: "/blog/late-payment-email", before: 266, after: 371 },
  { page: "/blog/net-30-terms", before: 198, after: 247 },
];

const impactSteps = [
  "Found the 12 posts that got new internal links on Sep 14",
  "Compared their clicks with 30 posts that got none",
  "Ran a significance test on the difference",
];

const linked = trafficPath([30, 32, 29, 33, 31, 30, 34, 38, 41, 40, 44, 46, 45, 49], 260, 90);
const unlinked = trafficPath([22, 21, 23, 22, 21, 23, 22, 22, 23, 22, 23, 22, 23, 23], 260, 90, 49);

function ChatPreview() {
  return (
    <div
      aria-hidden
      className="overflow-hidden rounded-2xl border border-edge bg-panel shadow-[0_32px_64px_-36px_rgba(31,45,61,0.45)]"
    >
      <div className="flex items-center gap-1.5 border-b border-edge bg-panel2/60 px-4 py-2.5">
        <span className="size-2.5 rounded-full bg-[#ff5f57]" />
        <span className="size-2.5 rounded-full bg-[#febc2e]" />
        <span className="size-2.5 rounded-full bg-[#28c840]" />
        <span className="ml-3 flex items-center gap-1.5 text-[11px] font-medium text-ink">
          <MessagesSquare size={12} className="text-accent" /> Ask Meelu · Analytics
        </span>
      </div>
      <div className="flex flex-col gap-3 p-4">
        <p className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-ink px-3.5 py-2 text-xs text-panel">
          Did the internal links I added to the blog in September help?
        </p>
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {impactSteps.map((step) => (
            <span key={step} className="flex items-center gap-1 text-[10px] text-sub">
              <Check size={11} className="shrink-0 text-good" />
              {step}
            </span>
          ))}
        </div>
        <div className="grid gap-3 sm:grid-cols-[1.25fr_1fr]">
          <div className="rounded-xl border border-edge bg-bg p-3">
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-medium text-ink">Weekly clicks</p>
              <span className="flex gap-2.5 text-[9px] text-sub">
                <span className="flex items-center gap-1">
                  <span className="h-0.5 w-3 rounded bg-accent" /> Linked posts
                </span>
                <span className="flex items-center gap-1">
                  <span className="h-0.5 w-3 rounded bg-faint" /> Other posts
                </span>
              </span>
            </div>
            <svg viewBox="0 0 260 90" className="mt-2 h-24 w-full" preserveAspectRatio="none">
              <defs>
                <linearGradient id="linked-fill" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0%" stopColor="var(--color-accent)" stopOpacity="0.2" />
                  <stop offset="100%" stopColor="var(--color-accent)" stopOpacity="0" />
                </linearGradient>
              </defs>
              <line x1="120" x2="120" y1="0" y2="90" stroke="var(--color-edge2)" strokeDasharray="3 3" />
              <path d={linked.area} fill="url(#linked-fill)" />
              <path d={linked.line} fill="none" stroke="var(--color-accent)" strokeWidth="2" />
              <path d={unlinked.line} fill="none" stroke="var(--color-faint)" strokeWidth="1.5" strokeDasharray="4 3" />
            </svg>
            <div className="mt-1 flex justify-between text-[9px] text-faint">
              <span>Aug</span>
              <span className="text-sub">Links added</span>
              <span>Oct</span>
            </div>
          </div>
          <div className="rounded-xl border border-edge bg-bg p-3">
            <p className="text-[11px] font-medium text-ink">Clicks, 28 days before → after</p>
            <div className="mt-2 flex flex-col gap-1.5 text-[10px]">
              {linkedPosts.map((row) => (
                <div key={row.page} className="flex items-center justify-between gap-2">
                  <span className="truncate font-mono text-sub">{row.page}</span>
                  <span className="shrink-0 text-ink">
                    {row.before} → <span className="font-semibold text-good">{row.after}</span>
                  </span>
                </div>
              ))}
            </div>
            <div className="mt-3 flex items-baseline gap-2 border-t border-edge pt-2">
              <span className="font-display text-xl font-semibold text-good">+31%</span>
              <span className="text-[10px] text-sub">vs +2% for other posts</span>
            </div>
          </div>
        </div>
        <p className="text-xs text-ink text-pretty">
          Yes. The 12 linked posts gained 31% more clicks, while posts without new links stayed flat. The gap is
          unlikely to be chance (p = 0.01).
        </p>
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-accent/30 bg-accent-soft px-3 py-2">
          <span className="flex items-center gap-1.5 text-[11px] text-ink">
            <Lightbulb size={12} className="text-accent" /> Suggestion: link 8 similar posts the same way
          </span>
          <span className="flex gap-1.5 text-[10px]">
            <span className="rounded-md bg-ink px-2.5 py-1 font-medium text-panel">Approve</span>
            <span className="rounded-md border border-edge2 bg-panel px-2.5 py-1 text-ink">Edit</span>
            <span className="rounded-md border border-edge2 bg-panel px-2.5 py-1 text-ink">Reject</span>
          </span>
        </div>
      </div>
    </div>
  );
}

function DashboardPreview() {
  return (
    <div
      aria-hidden
      className="overflow-hidden rounded-2xl border border-edge bg-panel shadow-[0_32px_64px_-36px_rgba(31,45,61,0.45)]"
    >
      <div className="flex items-center gap-1.5 border-b border-edge bg-panel2/60 px-4 py-2.5">
        <span className="size-2.5 rounded-full bg-[#ff5f57]" />
        <span className="size-2.5 rounded-full bg-[#febc2e]" />
        <span className="size-2.5 rounded-full bg-[#28c840]" />
      </div>
      <div className="flex">
        <div className="hidden w-36 shrink-0 border-r border-edge p-3 sm:block">
          <Logo size={16} className="px-2 pb-3" />
          {deskNav.map((desk) => (
            <div
              key={desk.label}
              className={`flex items-center gap-2 rounded-md px-2 py-1.5 text-[11px] ${desk.active ? "bg-accent-soft font-medium text-accent" : "text-sub"}`}
            >
              <desk.icon size={12} />
              {desk.label}
            </div>
          ))}
        </div>
        <div className="min-w-0 flex-1 p-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-base font-semibold text-ink">Overview</p>
              <p className="text-[11px] text-sub">What changed on your website this week.</p>
            </div>
            <span className="flex items-center gap-1 rounded-md border border-edge bg-bg px-2 py-1 text-[10px] text-sub">
              yoursite.com <ChevronDown size={10} />
            </span>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2 lg:grid-cols-4">
            {metrics.map((metric) => (
              <div key={metric.label} className="rounded-lg border border-edge bg-bg px-2.5 py-2">
                <p className="text-[10px] text-sub">{metric.label}</p>
                <p className="mt-0.5 flex items-baseline gap-1.5 text-sm font-semibold text-ink">
                  {metric.value}
                  <span
                    className={`rounded px-1 text-[9px] font-medium ${metric.good ? "bg-good/10 text-good" : "bg-bad/10 text-bad"}`}
                  >
                    {metric.change}
                  </span>
                </p>
              </div>
            ))}
          </div>
          <div className="mt-2 grid gap-2 lg:grid-cols-[1.4fr_1fr]">
            <div className="rounded-lg border border-edge bg-bg p-2.5">
              <p className="text-[11px] font-medium text-ink">Clicks from Google</p>
              <svg viewBox="0 0 300 110" className="mt-2 h-24 w-full" preserveAspectRatio="none">
                <defs>
                  <linearGradient id="traffic-fill" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="var(--color-accent)" stopOpacity="0.22" />
                    <stop offset="100%" stopColor="var(--color-accent)" stopOpacity="0" />
                  </linearGradient>
                </defs>
                {[0.25, 0.5, 0.75].map((y) => (
                  <line key={y} x1="0" x2="300" y1={110 * y} y2={110 * y} stroke="var(--color-edge)" />
                ))}
                <path d={traffic.area} fill="url(#traffic-fill)" />
                <path d={traffic.line} fill="none" stroke="var(--color-accent)" strokeWidth="2" />
              </svg>
              <div className="mt-1 flex justify-between text-[9px] text-faint">
                <span>Jun</span>
                <span>Jul</span>
                <span>Aug</span>
                <span>Sep</span>
                <span>Oct</span>
              </div>
            </div>
            <div className="rounded-lg border border-edge bg-bg p-2.5">
              <p className="text-[11px] font-medium text-ink">Top opportunities</p>
              <div className="mt-2 flex flex-col gap-1.5">
                {opportunities.map((item) => (
                  <div
                    key={item.label}
                    className="flex items-center gap-2 rounded-md border border-edge bg-panel px-2 py-1.5"
                  >
                    <span className={`grid size-5 shrink-0 place-items-center rounded ${item.tone}`}>
                      <item.icon size={11} />
                    </span>
                    <span className="min-w-0 flex-1 text-[10px] text-ink">{item.label}</span>
                    <ChevronRight size={10} className="text-faint" />
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function AgentPreview() {
  return (
    <div
      aria-hidden
      className="overflow-hidden rounded-2xl border border-edge bg-panel shadow-[0_32px_64px_-36px_rgba(31,45,61,0.45)]"
    >
      <div className="flex items-center justify-between border-b border-edge bg-panel2/60 px-5 py-3">
        <span className="flex items-center gap-2 text-sm font-medium text-ink">
          <MessagesSquare size={15} className="text-accent" /> Ask Meelu
        </span>
        <span className="text-xs text-faint">Analytics desk</span>
      </div>
      <div className="flex flex-col gap-4 p-5">
        <p className="ml-auto max-w-[80%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-sm text-panel">
          Which pages lost clicks this month, and why?
        </p>
        <div className="flex flex-col gap-1.5">
          {agentSteps.map((step) => (
            <p key={step.label} className="flex items-center gap-2 text-xs text-sub">
              <span className="grid size-5 shrink-0 place-items-center rounded bg-accent-soft text-accent">
                <step.icon size={11} />
              </span>
              {step.label}
              <Check size={12} className="ml-auto shrink-0 text-good" />
            </p>
          ))}
        </div>
        <div className="rounded-xl border border-edge bg-bg p-4">
          <p className="text-sm text-ink">Three pages account for most of the drop:</p>
          <div className="mt-3 divide-y divide-edge rounded-lg border border-edge bg-panel text-xs">
            {lostPages.map((row) => (
              <div key={row.page} className="grid grid-cols-[1.3fr_auto_1.4fr] items-center gap-3 px-3 py-2">
                <span className="truncate font-mono text-ink">{row.page}</span>
                <span className="font-medium text-bad">{row.change}</span>
                <span className="text-sub">{row.why}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-sm text-ink">
            Suggestion: put back the old title on /pricing. It ranked for &ldquo;invoice software pricing&rdquo; before
            the change.
          </p>
          <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
            <span className="rounded-md bg-ink py-2 text-center font-medium text-panel">Approve</span>
            <span className="rounded-md border border-edge2 py-2 text-center text-ink">Edit</span>
            <span className="rounded-md border border-edge2 py-2 text-center text-ink">Reject</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Home() {
  return (
    <div className="overflow-hidden">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(organizationSchema) }}
      />

      <section className="relative">
        <div
          aria-hidden
          className="absolute inset-0"
          style={{
            background: "radial-gradient(60% 55% at 50% 0%, var(--color-accent-soft), transparent 72%)",
          }}
        />
        <div className="relative mx-auto grid w-full max-w-7xl items-center gap-12 px-4 pb-16 pt-14 sm:px-6 sm:pt-20 lg:grid-cols-[1fr_1.2fr] lg:gap-16">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-accent-soft px-3 py-1 text-xs font-medium text-accent">
              <Sparkles size={13} /> AI marketing workspace
            </span>
            <h1 className="mt-5 font-display text-4xl font-semibold leading-[1.05] tracking-tight text-ink text-balance sm:text-5xl lg:text-[3.6rem]">
              Grow your website with an <span className="text-accent">AI marketing</span> partner.
            </h1>
            <p className="mt-6 max-w-lg text-base text-sub text-pretty sm:text-lg">
              Meelu reads your website and your search data, finds what is worth doing next and shows you the
              evidence. You decide what to act on.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
              <a
                href={signUpUrl}
                className="inline-flex h-12 items-center gap-2 rounded-lg bg-accent px-6 text-base font-medium text-white transition-colors hover:bg-accent-hi"
              >
                Get started with Meelu <ArrowRight size={18} />
              </a>
              <span className="inline-flex items-center gap-1.5 text-sm text-sub">
                <Check size={15} className="text-accent" /> Runs in your browser. Nothing to install.
              </span>
            </div>
            <p className="mt-4 text-xs text-faint">
              Your first website is free for one day.{" "}
              <Link
                href="/pricing"
                className="text-sub underline decoration-edge underline-offset-4 transition-colors hover:text-ink hover:decoration-accent"
              >
                See pricing
              </Link>
            </p>
          </div>
          <HeroShowcase
            slides={[
              { label: "Dashboard", content: <DashboardPreview /> },
              { label: "Ask Meelu", content: <ChatPreview /> },
            ]}
          />
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6">
        <div className="text-center">
          <h2 className="font-display text-3xl font-semibold tracking-tight text-ink text-balance sm:text-4xl">
            Everything you need to grow your website.
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-sub text-pretty">
            One workspace to improve your search visibility, write better content and track what works.
          </p>
        </div>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {features.map((feature) => (
            <div
              key={feature.title}
              className="rounded-2xl border border-edge bg-panel p-6 shadow-[0_12px_28px_-24px_rgba(31,45,61,0.45)]"
            >
              <span className="grid size-11 place-items-center rounded-xl bg-accent-soft text-accent">
                <feature.icon size={22} />
              </span>
              <h3 className="mt-4 text-lg font-semibold text-ink">{feature.title}</h3>
              <p className="mt-1.5 text-sm text-sub text-pretty">{feature.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6">
        <div className="grid items-center gap-8 rounded-3xl border border-edge bg-panel2/70 px-6 py-8 sm:px-10 lg:grid-cols-[1fr_2.4fr]">
          <div className="lg:border-r lg:border-edge2 lg:pr-8">
            <h2 className="font-display text-2xl font-semibold leading-tight tracking-tight text-ink sm:text-3xl">
              Connect your marketing stack.
            </h2>
            <p className="mt-2 text-sm text-sub text-pretty">
              Bring your CMS, email and social accounts into Meelu. It saves drafts there and posts only what you approve.
            </p>
          </div>
          <div className="grid gap-8 sm:grid-cols-3">
            {stack.map((group) => (
              <div key={group.title} className="flex flex-col items-center text-center">
                <div className="flex gap-2">
                  {group.items.map((brand) => (
                    <BrandTile key={brand.name} brand={brand} />
                  ))}
                </div>
                <p className="mt-3 text-sm font-semibold text-ink">{group.title}</p>
                <p className="text-xs text-sub">{group.examples}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6">
        <div className="text-center">
          <h2 className="font-display text-3xl font-semibold tracking-tight text-ink sm:text-4xl">From data to action.</h2>
          <p className="mt-2 text-sm text-sub text-pretty">
            A simple, focused workflow to find opportunities and grow your website.
          </p>
        </div>
        <ol className="mt-10 grid items-stretch gap-3 lg:grid-cols-[1fr_auto_1fr_auto_1fr_auto_1fr]">
          {steps.map((step, index) => (
            <li key={step.title} className="contents">
              {index > 0 && (
                <span aria-hidden className="hidden items-center text-accent lg:flex">
                  <ArrowRight size={18} />
                </span>
              )}
              <div className="rounded-2xl border border-edge bg-panel p-5">
                <span className="grid size-7 place-items-center rounded-md bg-accent text-sm font-semibold text-white">
                  {index + 1}
                </span>
                <p className="mt-3 font-semibold text-ink">{step.title}</p>
                <p className="mt-1 text-sm text-sub text-pretty">{step.body}</p>
              </div>
            </li>
          ))}
          <li aria-hidden className="relative hidden h-10 lg:col-start-3 lg:col-end-8 lg:block">
            <span className="absolute inset-x-[12%] top-0 h-5 rounded-b-2xl border-x-[1.5px] border-b-[1.5px] border-dashed border-accent/50" />
            <ArrowUp size={16} className="absolute -top-1.5 left-[12%] -translate-x-1/2 text-accent" />
          </li>
        </ol>
        <p className="mt-1 flex items-center justify-center gap-1.5 text-sm text-sub">
          <RotateCcw size={15} className="text-accent" /> What you learn feeds the next round of opportunities.
        </p>
      </section>

      <section className="mx-auto grid w-full max-w-7xl items-center gap-12 px-4 py-12 sm:px-6 lg:grid-cols-2">
        <AgentPreview />
        <div>
          <h2 className="font-display text-3xl font-semibold tracking-tight text-ink sm:text-4xl">
            More than an AI chatbot.
          </h2>
          <p className="mt-3 max-w-xl text-sub text-pretty">
            Meelu combines AI reasoning with SEO data and real statistics. It knows your website, remembers it between
            tasks and runs the numbers as SQL instead of guessing at them.
          </p>
          <ul className="mt-6 flex flex-col gap-3">
            {differences.map((line) => (
              <li key={line} className="flex items-center gap-3 text-ink">
                <Check size={20} className="shrink-0 text-accent" />
                {line}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 pb-20 pt-12 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-6 rounded-3xl bg-accent px-8 py-10 text-white sm:px-14">
          <div>
            <h2 className="font-display text-3xl font-semibold tracking-tight">Ready to grow your website?</h2>
            <p className="mt-2 text-white/80">Find the opportunities you might be missing.</p>
          </div>
          <a
            href={signUpUrl}
            className="inline-flex h-12 items-center gap-2 rounded-lg bg-panel px-6 font-medium text-ink transition-colors hover:bg-bg"
          >
            Get started with Meelu <ArrowRight size={18} />
          </a>
        </div>
      </section>
    </div>
  );
}
