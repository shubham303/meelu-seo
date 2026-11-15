import type { Metadata } from "next";
import Image from "next/image";
import { signUpUrl } from "@/components/get-started";
import { AuditForm } from "@/components/home/audit-form";
import { Integrations } from "@/components/home/integrations";
import { LogoMark } from "@/components/logo";
import { Story } from "@/components/home/story";
import { MAX_PAGES } from "@/lib/seo-audit/crawl";
import { site } from "@/lib/site";

export const metadata: Metadata = {
  alternates: { canonical: site.url },
};

type Desk = { name: string; tone: { bg: string; fg: string }; icon: string; summary: string };

const desks: Desk[] = [
  {
    name: "SEO",
    tone: { bg: "#eef2ff", fg: "#4338ca" },
    icon: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3",
    summary: "Helps you rank higher on Google by finding searches you can win and pages worth improving.",
  },
  {
    name: "Technical SEO",
    tone: { bg: "#fef2f2", fg: "#b91c1c" },
    icon: "M22 12h-4l-3 9L9 3l-3 9H2",
    summary: "Checks every page of your site and tells you what stops Google from showing it.",
  },
  {
    name: "Internal links",
    tone: { bg: "#f1f5f9", fg: "#334155" },
    icon: "M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1",
    summary: "Looks at how your pages link to each other and suggests the links worth adding.",
  },
  {
    name: "Analytics",
    tone: { bg: "#ecfdf5", fg: "#047857" },
    icon: "M3 3v18h18M7 15l4-4 3 3 5-6",
    summary: "Reads your Google numbers and explains what changed and why.",
  },
  {
    name: "Backlinks",
    tone: { bg: "#fffbeb", fg: "#b45309" },
    icon: "M4 12h16M12 4l8 8-8 8",
    summary: "Finds sites that could link to you and helps you ask them for a link.",
  },
  {
    name: "AI search",
    tone: { bg: "#f5f3ff", fg: "#6d28d9" },
    icon: "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z",
    summary: "Checks what AI assistants say about your topic and whether they mention you.",
  },
  {
    name: "Local SEO",
    tone: { bg: "#ecfeff", fg: "#0e7490" },
    icon: "M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z",
    summary: "Looks after your Google Business Profile and helps you collect and answer reviews.",
  },
  {
    name: "Content",
    tone: { bg: "#fdf2f8", fg: "#be185d" },
    icon: "M4 20h4L19 9l-4-4L4 16z",
    summary: "Writes new pages for your site with you, and you approve every draft.",
  },
  {
    name: "Social",
    tone: { bg: "#f8fafc", fg: "#0f172a" },
    icon: "M3 11v2a1 1 0 0 0 1 1h2l5 4V6l-5 4H4a1 1 0 0 0-1 1zM16 8a5 5 0 0 1 0 8M19 5a9 9 0 0 1 0 14",
    summary: "Writes X and LinkedIn posts with you and tracks how each one does.",
  },
];


const marquee: { name: string; icon: string }[] = [
  { name: "Search Console", icon: "googlesearchconsole" },
  { name: "Google Analytics", icon: "googleanalytics" },
  { name: "Business Profile", icon: "googlemaps" },
  { name: "Webflow", icon: "webflow" },
  { name: "WordPress.com", icon: "wordpress" },
  { name: "Contentful", icon: "contentful" },
  { name: "Gmail", icon: "gmail" },
  { name: "Resend", icon: "resend" },
  { name: "Mailchimp", icon: "mailchimp" },
  { name: "Kit", icon: "kit" },
  { name: "HubSpot", icon: "hubspot" },
  { name: "Notion", icon: "notion" },
  { name: "Google Docs", icon: "googledocs" },
  { name: "Reddit", icon: "reddit" },
  { name: "LinkedIn", icon: "linkedin" },
  { name: "X", icon: "x" },
  { name: "GitHub", icon: "github" },
  { name: "Linear", icon: "linear" },
  { name: "Jira", icon: "jira" },
  { name: "ChatGPT", icon: "openai" },
  { name: "Claude", icon: "claude" },
];

const faqs = [
  {
    q: "Do I need to know SEO?",
    a: "A basic understanding helps, such as knowing what Google rankings, clicks and links are, but you do not need to be an expert. Meelu explains every suggestion in plain words and shows the numbers behind it. If something is still unclear, you can ask the chat.",
  },
  {
    q: "Will Meelu change my website?",
    a: "No. Meelu makes suggestions and you decide what to do with them. It can save drafts in your CMS or your email, but it only publishes or sends what you approve, exactly as you approve it. The one exception is automatic replies to Google reviews, and only you can turn that on.",
  },
  {
    q: "What if I don’t use Search Console or Analytics?",
    a: "Site health, internal links and AI search only need your website, and backlinks only need the competitors you add. When you connect Search Console you also get search suggestions, and when you connect Analytics you get traffic and signup insights.",
  },
  {
    q: "How often do the agents run?",
    a: "Each agent has its own schedule, so some run every day and others once a month. You choose which desks are on for each site, and their agents then run on their own.",
  },
  {
    q: "Do I need my own AI key?",
    a: "No. Meelu picks the AI model and runs every task through its own account. Your plan includes credits, which pay for the AI models, web search and SEO data that Meelu uses for you.",
  },
  {
    q: "Is the SEO audit really free?",
    a: `Yes. Type your address above and Meelu reads up to ${MAX_PAGES} pages of your site. It shows every problem it finds and how to fix each one, and you don't need to sign up or pay to see any of it.`,
  },
];

const schema = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": `${site.url}/#organization`,
      name: site.name,
      url: site.url,
      logo: { "@type": "ImageObject", url: `${site.url}/meelu-logo.png`, width: 558, height: 144 },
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
    {
      "@type": "FAQPage",
      mainEntity: faqs.map((f) => ({
        "@type": "Question",
        name: f.q,
        acceptedAnswer: { "@type": "Answer", text: f.a },
      })),
    },
  ],
};

function Eyebrow({ children, className = "text-accent" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mb-2.5 text-[13px] font-bold uppercase tracking-[.08em] ${className}`}>{children}</div>;
}

function DeskIcon({ desk }: { desk: Desk }) {
  return (
    <div
      className="flex size-11 flex-none items-center justify-center rounded-xl"
      style={{ background: desk.tone.bg, color: desk.tone.fg }}
    >
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
        <path d={desk.icon} />
      </svg>
    </div>
  );
}

export default function Home() {
  return (
    <div className="overflow-hidden bg-white text-ink">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(schema) }} />

      <section style={{ background: "radial-gradient(1200px 500px at 70% 0%, #eef2ff, #fff 70%)" }}>
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center gap-12 px-4 pb-20 pt-14 sm:px-6 sm:pt-[72px]">
          <div className="min-w-0 flex-[1_1_480px]">
            <span className="mb-6 inline-flex items-center gap-2 rounded-full bg-accent-soft px-3.5 py-1 text-[13px] font-semibold lg:text-[15px] text-accent-hi">
              <span className="st-pulse size-2 rounded-full bg-accent" />
              Free SEO audit, no sign-up needed
            </span>
            <h1 className="mb-6 font-display text-[44px] font-extrabold leading-[1.02] tracking-[-0.025em] sm:text-[58px] lg:text-[76px]">
              Your website&rsquo;s <span className="text-accent">growth team.</span>
            </h1>
            <p className="mb-8 max-w-[600px] text-lg text-sub sm:text-[19px] lg:text-[21px] lg:leading-[1.55]">
              Meelu&rsquo;s agents check your website every few days and tell you what is worth fixing. You
              decide what to do, and nothing changes without your approval.
            </p>
            <AuditForm inputId="audit-url-hero" />
            <p className="mt-3 text-sm text-faint lg:text-[15px]">
              You don&rsquo;t need to sign up. Meelu reads up to {MAX_PAGES} pages and gives you your score in about a
              minute.{" "}
              <a href={signUpUrl} className="font-semibold text-accent-hi hover:text-[#312e81]">
                Or sign in with Google
              </a>{" "}
              to set up the full team.
            </p>
          </div>
          <div className="flex min-w-0 flex-[1_1_460px] justify-center">
            <Story />
          </div>
        </div>
      </section>

      <section className="overflow-hidden border-y border-panel2 py-[22px]" aria-label="Works with">
        <div className="st-marquee items-center text-base font-semibold text-sub">
          {[0, 1].map((copy) =>
            marquee.map((brand) => (
              <span
                key={`${copy}-${brand.name}`}
                aria-hidden={copy === 1}
                className={`inline-flex items-center gap-2.5 whitespace-nowrap opacity-75 grayscale transition hover:opacity-100 hover:grayscale-0 ${copy === 1 ? "st-marquee-copy" : ""}`}
              >
                <Image src={`/brand/${brand.icon}.svg`} alt="" width={22} height={22} />
                {brand.name}
              </span>
            )),
          )}
        </div>
      </section>

      <section id="how" className="scroll-mt-16 py-24">
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6">
          <div className="mx-auto mb-12 max-w-[680px] text-center">
            <Eyebrow>How it works</Eyebrow>
            <h2 className="mb-3 font-display text-[34px] font-bold tracking-[-0.02em] sm:text-[42px]">
              Set it up once, then just decide.
            </h2>
            <p className="text-lg text-sub">
              You don&rsquo;t have to start crawls, read long reports or remember which button does what.
            </p>
          </div>
          <div className="grid grid-cols-[repeat(auto-fit,minmax(min(300px,100%),1fr))] gap-5">
            <div className="rounded-[20px] border border-edge bg-white p-[26px]">
              <div className="mb-3.5 font-display text-[15px] font-extrabold text-accent">01</div>
              <h3 className="mb-2 font-display text-[22px] font-bold">Add your website</h3>
              <p className="mb-[18px] text-sub">
                Sign in with Google and type your website address. If you use Search Console and Analytics, connect
                them too.
              </p>
              <div className="flex items-center justify-between rounded-xl border border-edge bg-bg px-3.5 py-3 font-semibold">
                yourcompany.com
                <span className="rounded-full bg-accent px-3 py-[3px] text-[13px] text-white">Continue</span>
              </div>
            </div>
            <div className="rounded-[20px] border border-edge bg-white p-[26px]">
              <div className="mb-3.5 font-display text-[15px] font-extrabold text-accent">02</div>
              <h3 className="mb-2 font-display text-[22px] font-bold">Agents work on a schedule</h3>
              <p className="mb-[18px] text-sub">
                Every few days, each agent looks at your site, your Google data and your competitors, and it only
                speaks up when it finds something new.
              </p>
              <div className="flex flex-col gap-2 text-sm">
                <div className="flex items-center gap-2">
                  <span className="size-2 rounded-full bg-[#10b981]" />
                  Site audit · done 2h ago
                </div>
                <div className="flex items-center gap-2">
                  <span className="st-pulse size-2 rounded-full bg-accent" />
                  Link opportunities · working…
                </div>
                <div className="flex items-center gap-2">
                  <span className="size-2 rounded-full bg-edge2" />
                  AI answers check · in 3 days
                </div>
              </div>
            </div>
            <div className="rounded-[20px] border border-edge bg-white p-[26px]">
              <div className="mb-3.5 font-display text-[15px] font-extrabold text-accent">03</div>
              <h3 className="mb-2 font-display text-[22px] font-bold">You decide what makes sense</h3>
              <p className="mb-[18px] text-sub">
                Every suggestion explains why it matters and shows the numbers behind it. Meelu never changes your site
                on its own.
              </p>
              <div className="flex gap-2">
                <span className="inline-flex min-h-[38px] items-center rounded-xl bg-accent px-4 text-sm font-semibold text-white">
                  Fix now
                </span>
                <span className="inline-flex min-h-[38px] items-center rounded-xl border border-edge2 px-4 text-sm font-semibold">
                  Discard
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="agents" className="scroll-mt-16 bg-bg py-24">
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-6">
            <div className="max-w-[640px]">
              <Eyebrow>Your desks</Eyebrow>
              <h2 className="mb-3 font-display text-[34px] font-bold tracking-[-0.02em] sm:text-[42px]">
                {desks.length} desks. One inbox.
              </h2>
              <p className="text-lg text-sub">
                Each desk looks after one part of your website. Turn on the ones you need and they work on their own,
                while you see all their suggestions in one place.
              </p>
            </div>
            <a
              href={signUpUrl}
              className="inline-flex min-h-12 items-center rounded-xl border border-edge2 bg-white px-[22px] font-semibold text-ink hover:bg-panel2"
            >
              Meet them on your site
            </a>
          </div>
          <div className="grid grid-cols-[repeat(auto-fill,minmax(min(340px,100%),1fr))] gap-4">
            {desks.map((desk) => (
              <div
                key={desk.name}
                className="flex flex-col gap-3 rounded-[20px] border border-edge bg-white p-[22px] transition duration-200 hover:-translate-y-1 hover:shadow-[0_16px_40px_rgba(79,70,229,0.12)] motion-reduce:hover:translate-y-0"
              >
                <div className="flex items-center gap-3">
                  <DeskIcon desk={desk} />
                  <h3 className="font-display text-[19px] font-bold">{desk.name}</h3>
                </div>
                <p className="text-[15px] text-sub">{desk.summary}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-24">
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center gap-14 px-4 sm:px-6">
          <div className="min-w-0 flex-[1_1_420px]">
            <Eyebrow>Meelu suggests, you decide</Eyebrow>
            <h2 className="mb-3.5 font-display text-[32px] font-bold tracking-[-0.02em] sm:text-[40px]">
              Every suggestion comes with its proof.
            </h2>
            <p className="mb-[18px] text-lg text-sub">
              Each suggestion explains the problem and shows the data behind it, so you can decide quickly.
            </p>
            <div className="flex flex-col gap-2.5 text-base">
              <span>✓ Plain words instead of SEO jargon</span>
              <span>✓ Real numbers from your own Google data</span>
              <span>✓ Nothing changes on your site until you approve</span>
            </div>
          </div>
          <div className="min-w-0 flex-[1_1_440px]">
            <div className="rounded-[20px] border border-edge bg-white p-6 shadow-[0_24px_60px_rgba(15,23,42,0.08)]">
              <div className="mb-2.5 flex gap-2">
                <span className="rounded-full bg-[#ecfdf5] px-3 py-[3px] text-[13px] font-semibold text-good">
                  Improve a page
                </span>
                <span className="rounded-full bg-[#fef2f2] px-3 py-[3px] text-[13px] font-semibold text-bad">
                  High impact
                </span>
              </div>
              <h3 className="mb-1.5 font-display text-[21px] font-bold">Rewrite the Google title of /blog/email-templates</h3>
              <p className="mb-4 text-sub">
                It ranks 4th, where a page usually gets about 6% of clicks, but yours gets 0.6%. The title says
                nothing about what&rsquo;s inside.
              </p>
              <div className="mb-4 grid grid-cols-3 gap-2">
                {[
                  ["8,900", "views / month"],
                  ["0.6%", "click rate"],
                  ["#4", "position"],
                ].map(([value, label]) => (
                  <div key={label} className="rounded-xl border border-edge bg-bg p-2.5">
                    <div className="font-bold">{value}</div>
                    <div className="text-xs text-faint">{label}</div>
                  </div>
                ))}
              </div>
              <div className="flex flex-wrap gap-2">
                <span className="inline-flex min-h-[42px] items-center rounded-xl bg-accent px-5 font-semibold text-white">
                  Fix now
                </span>
                <span className="inline-flex min-h-[42px] items-center rounded-xl border border-edge2 px-5 font-semibold">
                  Discard
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="bg-[#13112e] py-24 text-white">
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center gap-14 px-4 sm:px-6">
          <div className="order-2 min-w-0 flex-[1_1_440px]">
            <Eyebrow className="text-[#a5b4fc]">Ask anything</Eyebrow>
            <h2 className="mb-3.5 font-display text-[32px] font-bold tracking-[-0.02em] sm:text-[40px]">
              Need something specific? Just ask.
            </h2>
            <p className="text-lg text-[#c7d2fe]">
              The chat knows your site, your Google data and what your agents found. You can ask it a question, plan
              a new page with it or have it check a competitor.
            </p>
          </div>
          <div className="order-1 min-w-0 flex-[1_1_460px]">
            <div className="flex flex-col gap-3.5 rounded-[20px] border border-white/[.12] bg-white/[.06] p-[22px]">
              <div className="self-end rounded-[16px_16px_4px_16px] bg-accent px-4 py-2.5 text-[15px]">
                Why did signups drop last week?
              </div>
              <div className="flex gap-2.5">
                <div className="flex size-[30px] flex-none items-center justify-center">
                  <LogoMark size={20} tone="dark" />
                </div>
                <div className="rounded-[4px_16px_16px_16px] bg-white/[.08] px-4 py-3 text-[15px] text-[#e0e7ff]">
                  Signups fell 23%, and most of the drop comes from Google visits to /pricing, which fell 61% after Nov
                  12. On that day, those pages started telling Google not to show them. Want to fix it?
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="integrations" className="scroll-mt-16 bg-bg py-24">
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6">
          <div className="mx-auto mb-10 max-w-[720px] text-center">
            <Eyebrow>Integrations</Eyebrow>
            <h2 className="mb-3 font-display text-[34px] font-bold tracking-[-0.02em] sm:text-[42px]">
              Works inside the tools you already use.
            </h2>
            <p className="text-lg text-sub">
              Connect your tools and Meelu works with them for you, but nothing goes out until you say yes.
            </p>
          </div>
          <Integrations />
        </div>
      </section>

      <section id="faq" className="scroll-mt-16 py-24">
        <div className="mx-auto grid max-w-[1200px] gap-10 px-4 sm:px-6 lg:grid-cols-[360px_1fr] lg:gap-16">
          <div>
            <Eyebrow>Questions</Eyebrow>
            <h2 className="mb-3 font-display text-[32px] font-bold tracking-[-0.02em] sm:text-[40px]">
              Before you start.
            </h2>
            <p className="text-lg text-sub">
              Still curious?{" "}
              <a href={`${site.docsUrl}/faq`} className="font-semibold text-accent-hi hover:text-[#312e81]">
                Read the full FAQ
              </a>
              .
            </p>
          </div>
          <div className="border-b border-edge">
            {faqs.map((faq, i) => (
              <details key={faq.q} open={i === 0} className="group border-t border-edge py-5">
                <summary className="flex cursor-pointer list-none justify-between gap-4 text-lg font-semibold [&::-webkit-details-marker]:hidden">
                  <span>{faq.q}</span>
                  <span className="text-accent group-open:hidden">+</span>
                  <span className="hidden text-accent group-open:inline">−</span>
                </summary>
                <p className="mt-2.5 text-sub">{faq.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section className="pb-24">
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6">
          <div
            className="grid items-center gap-8 rounded-[28px] bg-accent px-6 py-12 text-white sm:px-12 lg:grid-cols-[1fr_520px] lg:gap-16"
            style={{ backgroundImage: "radial-gradient(600px 300px at 80% 0%, #6366f1, transparent)" }}
          >
            <div>
              <h2 className="mb-3 font-display text-[32px] font-bold leading-[1.15] tracking-[-0.02em] sm:text-[40px]">
                See what Meelu finds on your site.
              </h2>
              <p className="text-lg text-[#e0e7ff]">Start with a free SEO audit, which needs no card and no sign-up.</p>
            </div>
            <div>
              <AuditForm inputId="audit-url-cta" />
              <a href={signUpUrl} className="mt-4 inline-block text-sm font-semibold text-white underline underline-offset-4">
                Or set up the full team
              </a>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
