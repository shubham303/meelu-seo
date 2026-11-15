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

type Agent = { name: string; job: string };
type Desk = { name: string; tone: { bg: string; fg: string }; icon: string; agents: Agent[]; chatOnly?: string };

const desks: Desk[] = [
  {
    name: "SEO",
    tone: { bg: "#eef2ff", fg: "#4338ca" },
    icon: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3",
    agents: [
      { name: "Striking distance", job: "Searches where you are just off page 1, and the page to improve or write." },
      { name: "Low click rate titles", job: "Pages that rank well but few people click, with a better title and description." },
      { name: "Split searches", job: "Two of your pages competing for one search, and which one should lead." },
      { name: "Fading pages", job: "Pages that slowly lost their Google clicks and need a refresh." },
      { name: "Find competitors", job: "Your ten closest competitors, from the web and from who outranks you on Google." },
      { name: "Competitor gaps", job: "Searches your competitors win and you do not, as new page ideas." },
    ],
  },
  {
    name: "Technical SEO",
    tone: { bg: "#fef2f2", fg: "#b91c1c" },
    icon: "M22 12h-4l-3 9L9 3l-3 9H2",
    agents: [
      {
        name: "Site audit",
        job: "Reads every page like Google does, on a computer and a phone, and explains what holds each one back.",
      },
    ],
  },
  {
    name: "Internal links",
    tone: { bg: "#f1f5f9", fg: "#334155" },
    icon: "M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1",
    agents: [
      { name: "Orphan and buried pages", job: "Pages nothing links to, or buried deep, and where a link to them fits." },
      { name: "Unlinked mentions", job: "Sentences that already name one of your pages but do not link to it." },
      { name: "New pages", job: "A link from an established page for every page you just published." },
      { name: "Links to money pages", job: "Links from your strongest articles to the pages that earn." },
      { name: "Link cleanup", job: "Off-topic links, over-linked pages and links into dead ends." },
      { name: "Pillar pages", job: "Topics spread over several pages with no page that ties them together." },
    ],
  },
  {
    name: "Analytics",
    tone: { bg: "#ecfdf5", fg: "#047857" },
    icon: "M3 3v18h18M7 15l4-4 3 3 5-6",
    agents: [
      { name: "What changed", job: "Real changes in your traffic, and the most likely reason." },
      { name: "Funnel watch", job: "Where visitors drop off on the way to signing up, by device and browser." },
      { name: "Page change impact", job: "Whether a page edit helped or hurt its clicks and signups." },
      { name: "Social post impact", job: "Whether your X and LinkedIn posts moved visits, searches or signups." },
      { name: "Channel mix", job: "Which channels grow, shrink or convert best, AI assistants included." },
      { name: "Tracking check", job: "Search clicks and Analytics visits that do not add up, a sign of broken tracking." },
      { name: "Patterns", job: "Your weekly and seasonal rhythms, so a normal dip is not chased." },
      { name: "Topic performance", job: "Which topics bring visitors and which bring customers." },
    ],
  },
  {
    name: "Backlinks",
    tone: { bg: "#fffbeb", fg: "#b45309" },
    icon: "M4 12h16M12 4l8 8-8 8",
    agents: [
      { name: "Link opportunities", job: "Sites that link to your competitors and would likely link to you too." },
    ],
  },
  {
    name: "AI search",
    tone: { bg: "#f5f3ff", fg: "#6d28d9" },
    icon: "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z",
    agents: [
      {
        name: "AI answers check",
        job: "Asks ChatGPT, Claude and Google's AI Overviews what your buyers ask, and explains where you are missing.",
      },
    ],
  },
  {
    name: "Local SEO",
    tone: { bg: "#ecfeff", fg: "#0e7490" },
    icon: "M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z",
    agents: [
      { name: "Review replies", job: "A draft reply for every new Google review, posted when you approve it, or on its own only if you switch that on." },
      { name: "Profile vs website", job: "Business Profile details that do not match your website." },
    ],
  },
  {
    name: "Content",
    tone: { bg: "#fdf2f8", fg: "#be185d" },
    icon: "M4 20h4L19 9l-4-4L4 16z",
    agents: [],
    chatOnly:
      "Writes the pages you choose with you: keyword, outline, draft, title and description. You put it on your site, or use Export to CMS to save it as a draft there.",
  },
  {
    name: "Social",
    tone: { bg: "#f8fafc", fg: "#0f172a" },
    icon: "M3 11v2a1 1 0 0 0 1 1h2l5 4V6l-5 4H4a1 1 0 0 0-1 1zM16 8a5 5 0 0 1 0 8M19 5a9 9 0 0 1 0 14",
    agents: [],
    chatOnly: "Drafts X and LinkedIn posts with you and publishes only the text you approved, then tracks how each one did.",
  },
];

const agentCount = desks.reduce((n, d) => n + d.agents.length, 0);
const scheduledDesks = desks.filter((d) => d.agents.length > 0).length;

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
    a: "No. Meelu explains every suggestion in plain words, with the numbers behind it. If something is unclear, ask the chat.",
  },
  {
    q: "Will Meelu change my website?",
    a: "No. Meelu suggests; you decide. It can save drafts in your CMS or your email, but it publishes, posts or sends only what you approved, exactly as you approved it. The one exception is yours to turn on: automatic replies to Google reviews.",
  },
  {
    q: "What if I don’t use Search Console or Analytics?",
    a: "Site health, internal links and AI search work from your website alone, and backlinks from the competitors you add. Connecting Search Console turns on the search suggestions, and Analytics adds the traffic and signup insights.",
  },
  {
    q: "How often do the agents run?",
    a: "Each agent has its own schedule, from every day to once a month, set for what it checks. You choose which desks are on for each site, and their agents run by themselves.",
  },
  {
    q: "Can I use my own AI key?",
    a: "Yes. Add your own Anthropic or OpenRouter key in Settings and your agents and chat run on your own account.",
  },
  {
    q: "Is the SEO audit really free?",
    a: `Yes. Type your address above and Meelu reads up to ${MAX_PAGES} pages and shows every problem it found, with how to fix each one. No sign-up, nothing hidden.`,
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
            <span className="mb-5 inline-flex items-center gap-1.5 rounded-full bg-accent-soft px-3 py-[3px] text-[13px] font-semibold text-accent-hi">
              <span className="st-pulse size-2 rounded-full bg-accent" />
              Free SEO audit · no sign-up
            </span>
            <h1 className="mb-5 font-display text-[44px] font-extrabold leading-[1.04] tracking-[-0.02em] sm:text-[58px]">
              Your website&rsquo;s <span className="text-accent">growth team.</span>
            </h1>
            <p className="mb-7 max-w-[540px] text-lg text-sub sm:text-[19px]">
              Meelu&rsquo;s agents check your site, your Google data and your competitors every few days. Then they
              tell you, in plain words, what to fix, what to write and who to ask for a link. You decide. Nothing
              changes without you.
            </p>
            <AuditForm inputId="audit-url-hero" />
            <p className="mt-3 text-sm text-faint">
              No sign-up needed. Meelu reads up to {MAX_PAGES} pages and shows your score in about a minute.{" "}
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
              Set it up once. Then just decide.
            </h2>
            <p className="text-lg text-sub">No crawls to start, no reports to read, no buttons to remember.</p>
          </div>
          <div className="grid grid-cols-[repeat(auto-fit,minmax(min(300px,100%),1fr))] gap-5">
            <div className="rounded-[20px] border border-edge bg-white p-[26px]">
              <div className="mb-3.5 font-display text-[15px] font-extrabold text-accent">01</div>
              <h3 className="mb-2 font-display text-[22px] font-bold">Add your website</h3>
              <p className="mb-[18px] text-sub">
                Sign in with Google, type your address, connect Search Console and Analytics if you have them.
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
                Each one re-reads your site, your Google data and your competitors every few days, and only speaks up
                when it finds something new.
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
                Every suggestion says why it matters and shows the numbers. Meelu never changes your site on its own.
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
              <Eyebrow>Your agents</Eyebrow>
              <h2 className="mb-3 font-display text-[34px] font-bold tracking-[-0.02em] sm:text-[42px]">
                {agentCount} specialists. One inbox.
              </h2>
              <p className="text-lg text-sub">
                They sit on {scheduledDesks} desks. Turn on the desks you need and their agents run by themselves.
                Everything they find lands in the same place, in the same plain words.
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
                  <div>
                    <h3 className="font-display text-[19px] font-bold">{desk.name}</h3>
                    <div className="text-[13px] text-faint">
                      {desk.agents.length > 0
                        ? `${desk.agents.length} agent${desk.agents.length === 1 ? "" : "s"} on a schedule`
                        : "In chat, when you ask"}
                    </div>
                  </div>
                </div>
                {desk.chatOnly ? (
                  <p className="text-[15px] text-sub">{desk.chatOnly}</p>
                ) : (
                  <ul className="flex flex-col gap-2.5">
                    {desk.agents.map((agent) => (
                      <li key={agent.name} className="text-[15px]">
                        <b className="font-semibold text-ink">{agent.name}</b>
                        <span className="text-sub"> — {agent.job}</span>
                      </li>
                    ))}
                  </ul>
                )}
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
              You don&rsquo;t need to know what a canonical tag is. Meelu tells you what&rsquo;s wrong, what it&rsquo;s
              costing you and what happens if you say yes.
            </p>
            <div className="flex flex-col gap-2.5 text-base">
              <span>✓ Plain words, no SEO jargon</span>
              <span>✓ The numbers behind it, from your own Google data</span>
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
                It ranks 4th, which usually gets about 6% of clicks. Yours gets 0.6%, because the title says nothing
                about what&rsquo;s inside.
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
              The chat knows your site, your Google data and everything your agents found. Ask a question, plan a page
              or check a competitor.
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
                  Signups fell 23%. Almost all of it is Google visits to /pricing, which dropped 61% after Nov 12, the
                  day those pages started telling Google not to show them. Want to fix it?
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
              Connect them once. Then ask in chat: Meelu reads from them, saves drafts in them, and only sends or
              publishes what you approve.
            </p>
          </div>
          <Integrations />
        </div>
      </section>

      <section id="faq" className="scroll-mt-16 py-24">
        <div className="mx-auto max-w-[820px] px-4 sm:px-6">
          <h2 className="mb-6 text-center font-display text-[32px] font-bold tracking-[-0.02em] sm:text-[40px]">
            Questions
          </h2>
          {faqs.map((faq, i) => (
            <details key={faq.q} open={i === 0} className="group border-t border-edge px-1 py-5">
              <summary className="flex cursor-pointer list-none justify-between gap-4 text-lg font-semibold [&::-webkit-details-marker]:hidden">
                <span>{faq.q}</span>
                <span className="text-accent group-open:hidden">+</span>
                <span className="hidden text-accent group-open:inline">−</span>
              </summary>
              <p className="mt-2.5 text-sub">{faq.a}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="pb-24">
        <div className="mx-auto max-w-[1200px] px-4 sm:px-6">
          <div
            className="flex flex-col items-center rounded-[28px] bg-accent px-6 py-14 text-center text-white sm:px-10"
            style={{ backgroundImage: "radial-gradient(600px 300px at 80% 0%, #6366f1, transparent)" }}
          >
            <h2 className="mb-3 font-display text-[32px] font-bold tracking-[-0.02em] sm:text-[40px]">
              See what Meelu finds on your site.
            </h2>
            <p className="mb-7 text-lg text-[#e0e7ff]">Start with a free SEO audit. No card, no sign-up.</p>
            <div className="w-full max-w-[560px] text-left">
              <AuditForm inputId="audit-url-cta" />
            </div>
            <a href={signUpUrl} className="mt-4 text-sm font-semibold text-white underline underline-offset-4">
              Or set up the full team
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
