"use client";

import Image from "next/image";
import { useState } from "react";
import { LogoMark } from "@/components/logo";

type App = { name: string; icon?: string; mark?: string; color?: string };

type Category = {
  id: string;
  label: string;
  apps: App[];
  reads: string;
  writes: string;
  ask: string;
  reply: string;
  cta: string;
};

const categories: Category[] = [
  {
    id: "google",
    label: "Google data",
    apps: [
      { name: "Search Console", icon: "googlesearchconsole" },
      { name: "Google Analytics", icon: "googleanalytics" },
      { name: "Business Profile", icon: "googlemaps" },
    ],
    reads:
      "Searches, clicks and rankings; visitors, sources and signups; your profile, reviews and local searches. Synced every day, with history that keeps growing.",
    writes: "Review replies, profile updates and profile posts, only as you approved them, unless you switch on automatic review replies. Every profile change is logged.",
    ask: "Which pages lost Google clicks this month?",
    reply: "4 pages lost clicks. /pricing lost the most (−61%) after it was hidden from Google on Nov 12.",
    cta: "Show me the fix",
  },
  {
    id: "cms",
    label: "CMS",
    apps: [
      { name: "Webflow", icon: "webflow" },
      { name: "Contentful", icon: "contentful" },
      { name: "WordPress.com", icon: "wordpress" },
    ],
    reads: "Your collections, entries and posts, so suggestions match what is really on your site.",
    writes: "New pages and edits saved as drafts. A Webflow item goes live only when you ask for it.",
    ask: "Save the small-teams guide as a draft in Webflow.",
    reply:
      "Ready to save “The best help desk for small teams” to your Blog collection as a draft, with title, description and page address filled in.",
    cta: "Save draft",
  },
  {
    id: "email",
    label: "Email",
    apps: [
      { name: "Gmail", icon: "gmail" },
      { name: "Outlook", mark: "O", color: "#0078D4" },
      { name: "Resend", icon: "resend" },
      { name: "Mailchimp", icon: "mailchimp" },
      { name: "Kit", icon: "kit" },
    ],
    reads: "Mail you point it at, past newsletters and broadcasts.",
    writes:
      "Email and newsletter drafts in your own account. An Outlook draft or a Resend email is sent only after you approve it.",
    ask: "Draft link requests to the 3 sites from this week.",
    reply: "I wrote 3 short emails, each saying why your product fits their page. They are in your Gmail drafts.",
    cta: "Open drafts",
  },
  {
    id: "social",
    label: "Social",
    apps: [
      { name: "X", icon: "x" },
      { name: "LinkedIn", icon: "linkedin" },
    ],
    reads: "Your posts and how they did, next to your Google and site traffic.",
    writes: "Text posts you wrote or approved, published from your account.",
    ask: "Which of my posts helped Google traffic?",
    reply:
      "Posts about one feature did. Your Nov 10 shared-inbox post was followed by +38% Google views for “shared inbox” over 3 days.",
    cta: "Draft a similar post",
  },
  {
    id: "community",
    label: "Community",
    apps: [{ name: "Reddit", icon: "reddit" }],
    reads: "Threads you share with Meelu.",
    writes: "A post or reply you wrote or approved, in the community you picked.",
    ask: "Help me reply to this r/CustomerSuccess thread.",
    reply: "Here is a short, helpful reply that answers the question first and mentions your product once, at the end.",
    cta: "Post reply",
  },
  {
    id: "crm",
    label: "CRM",
    apps: [
      { name: "HubSpot", icon: "hubspot" },
      { name: "Attio", mark: "A", color: "#0f172a" },
      { name: "Pipedrive", mark: "P", color: "#017737" },
    ],
    reads: "Nothing. Meelu only adds to it.",
    writes: "Contacts you approved, such as the editors you emailed for links.",
    ask: "Add the 3 editors I emailed to HubSpot.",
    reply: "Ready to add 3 contacts with their site and the date you emailed them.",
    cta: "Add contacts",
  },
  {
    id: "docs",
    label: "Docs",
    apps: [
      { name: "Notion", icon: "notion" },
      { name: "Google Docs", icon: "googledocs" },
    ],
    reads: "Pages and documents you point it at, like a brand guide or briefs.",
    writes: "New pages, database rows and comments for you to review. It never changes what you wrote.",
    ask: "Put this month’s content plan in Notion.",
    reply: "I made a page with the 4 ideas, their search numbers and why each one, ready for your team.",
    cta: "Create page",
  },
  {
    id: "issues",
    label: "Issues",
    apps: [
      { name: "GitHub", icon: "github" },
      { name: "Linear", icon: "linear" },
      { name: "Jira", icon: "jira" },
    ],
    reads: "Issues in the project you pick.",
    writes: "Issues, comments and links you approved, so a site-health fix reaches your developers.",
    ask: "Send the slow-blog-pages fix to Linear.",
    reply: "Ready to create “Blog header images are 3.2 MB” in the Website project with the 12 pages and the fix.",
    cta: "Create issue",
  },
];

export function Integrations() {
  const [active, setActive] = useState(categories[0].id);
  const cat = categories.find((c) => c.id === active) ?? categories[0];

  return (
    <div>
      <div className="mb-7 flex flex-wrap justify-center gap-2" role="tablist" aria-label="Integration categories">
        {categories.map((c) => (
          <button
            key={c.id}
            type="button"
            role="tab"
            id={`integration-tab-${c.id}`}
            aria-selected={c.id === active}
            aria-controls="integration-panel"
            onClick={() => setActive(c.id)}
            className={`inline-flex min-h-11 cursor-pointer items-center rounded-xl border px-[18px] text-[15px] font-semibold transition-colors ${
              c.id === active
                ? "border-transparent bg-accent text-white hover:bg-accent-hi"
                : "border-edge2 bg-white text-ink hover:bg-panel2"
            }`}
          >
            {c.label}
          </button>
        ))}
      </div>
      <div
        id="integration-panel"
        role="tabpanel"
        aria-labelledby={`integration-tab-${cat.id}`}
        className="flex flex-wrap items-stretch gap-6"
      >
        <div className="flex min-w-0 flex-[1_1_420px] flex-col gap-[18px] rounded-[20px] border border-edge bg-white p-7">
          <div className="flex flex-wrap gap-2.5">
            {cat.apps.map((app) => (
              <span
                key={app.name}
                className="inline-flex items-center gap-2.5 rounded-xl border border-edge bg-white px-3.5 py-2 font-semibold"
              >
                {app.icon ? (
                  <Image src={`/brand/${app.icon}.svg`} alt="" width={22} height={22} />
                ) : (
                  <span
                    className="flex size-[22px] items-center justify-center rounded-md text-[11px] font-extrabold text-white"
                    style={{ background: app.color }}
                  >
                    {app.mark}
                  </span>
                )}
                {app.name}
              </span>
            ))}
          </div>
          <div>
            <div className="mb-1.5 text-[13px] font-bold uppercase tracking-[.06em] text-faint">Meelu reads</div>
            <div className="text-[#334155]">{cat.reads}</div>
          </div>
          <div>
            <div className="mb-1.5 text-[13px] font-bold uppercase tracking-[.06em] text-faint">
              Meelu writes, after you approve
            </div>
            <div className="text-[#334155]">{cat.writes}</div>
          </div>
        </div>
        <div className="flex min-w-0 flex-[1_1_420px] flex-col justify-center gap-3.5 rounded-[20px] bg-[#13112e] p-6">
          <div className="max-w-[85%] self-end rounded-[16px_16px_4px_16px] bg-accent px-4 py-2.5 text-[15px] text-white">
            {cat.ask}
          </div>
          <div className="flex gap-2.5">
            <div className="flex size-[30px] flex-none items-center justify-center">
              <LogoMark size={20} tone="dark" />
            </div>
            <div className="rounded-[4px_16px_16px_16px] bg-white/[.08] px-4 py-3 text-[15px] text-[#e0e7ff]">{cat.reply}</div>
          </div>
          <div className="flex flex-wrap gap-2 pl-10">
            <span className="inline-flex min-h-[38px] items-center rounded-xl bg-accent px-4 text-sm font-semibold text-white">
              {cat.cta}
            </span>
            <span className="inline-flex min-h-[38px] items-center rounded-xl bg-white/10 px-4 text-sm font-semibold text-white">
              Edit first
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
