import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Copy,
  Gauge,
  Layers,
  Search,
  SmilePlus,
  Unlink,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { CHECK_TOTAL } from "@/lib/seo-audit/catalog";
import { MAX_PAGES } from "@/lib/seo-audit/audit";
import { MAX_LINKS } from "@/lib/link-check/run";
import { CLUSTER_LIMITS } from "@/lib/keyword-clusters/limits";
import { ToolSection, toolContainer } from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const title = "Free SEO and marketing tools";
const description =
  "Seven free SEO and content tools, including an SEO audit, a broken link checker, keyword clustering and an AI content detector. You can use all of them without signing up.";

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: `${site.url}/tools` },
  openGraph: pageOpenGraph({ title, description, url: `${site.url}/tools`, type: "website" }),
};

type Tool = {
  href: string;
  icon: LucideIcon;
  name: string;
  tagline: string;
  body: string;
  note?: string;
};

type Group = {
  heading: string;
  blurb: string;
  tools: Tool[];
};

const groups: Group[] = [
  {
    heading: "Search and content",
    blurb: "Crawl a site to find technical problems, then check what its pages actually say.",
    tools: [
      {
        href: "/tools/seo-audit",
        icon: Search,
        name: "SEO audit",
        tagline: "Website SEO checker and technical site crawler",
        body: `Crawl a domain, a page or a sitemap of up to ${MAX_PAGES} URLs and get ${CHECK_TOTAL} technical checks in a table you can export. The checks cover titles, canonicals, redirects, structured data, hreflang and whether AI crawlers can get in.`,
      },
      {
        href: "/tools/broken-link-checker",
        icon: Unlink,
        name: "Broken link checker",
        tagline: "Dead link finder and 404 checker",
        body: `Test up to ${MAX_LINKS} internal links, external links and images to find 404s, dead domains and redirect chains. Each problem shows the page it is on and the link text, so you can fix it quickly.`,
      },
      {
        href: "/tools/keyword-clustering-tool",
        icon: Layers,
        name: "Keyword clustering tool",
        tagline: "Group keywords into pages by search intent",
        body: `Start from up to ${CLUSTER_LIMITS.maxSeeds} seed keywords and the tool groups them by what the searcher wants. Each group is checked against Google's top 10 results and the real search volume of each phrase.`,
      },
      {
        href: "/tools/readability-checker",
        icon: Gauge,
        name: "Readability checker",
        tagline: "Flesch, grade level and the sentences that hurt your score",
        body: "Get six readability scores and see the long sentences, hard words and passive voice that pull each score down.",
        note: "Nothing uploaded",
      },
      {
        href: "/tools/similarity-checker",
        icon: Copy,
        name: "Similarity checker",
        tagline: "Duplicate content and shared passages",
        body: "Compare two documents or URLs to see how much text they share. The tool checks in both directions, because your text in theirs is not the same as their text in yours.",
        note: "Nothing uploaded",
      },
      {
        href: "/tools/ai-content-detector",
        icon: Bot,
        name: "AI content detector",
        tagline: "Does this text read as machine-written?",
        body: "A real AI model runs in your browser instead of a rule of thumb. It tells you its own error rate and warns you that it can wrongly flag formal or non-native English.",
        note: "Runs in browser",
      },
    ],
  },
  {
    heading: "Customers and feedback",
    blurb: "Upload a file you already have, and the tool reads every row in it.",
    tools: [
      {
        href: "/tools/review-sentiment-analyzer",
        icon: SmilePlus,
        name: "Review sentiment analysis",
        tagline: "Score a CSV of reviews positive, negative or neutral",
        body: "The tool labels every review and ranks complaints by how often they come up. It also finds reviews where the star rating does not match the words.",
        note: "Nothing uploaded",
      },
    ],
  },
];

export default function ToolsPage() {
  return (
    <div>
      <section
        className="border-b border-edge"
        style={{ background: "radial-gradient(1200px 500px at 70% 0%, #eef2ff, #fff 70%)" }}
      >
        <div className={`${toolContainer} pb-16 pt-14 sm:pb-20 sm:pt-[72px]`}>
          <h1 className="font-display text-[40px] font-extrabold leading-[1.04] tracking-[-0.025em] text-ink text-balance sm:text-[52px] lg:text-[60px]">
            Free tools
          </h1>
          <p className="mt-5 max-w-[680px] text-lg leading-relaxed text-sub text-pretty">{description}</p>
        </div>
      </section>

      {groups.map((group, index) => (
        <ToolSection
          key={group.heading}
          tone={index % 2 === 0 ? "tint" : "white"}
          eyebrow={`${group.tools.length} ${group.tools.length === 1 ? "tool" : "tools"}`}
          title={group.heading}
          lead={<p>{group.blurb}</p>}
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {group.tools.map((tool) => (
              <Link
                key={tool.href}
                href={tool.href}
                className="group flex flex-col rounded-[20px] border border-edge bg-white p-[22px] transition duration-200 hover:-translate-y-1 hover:shadow-[0_16px_40px_rgba(79,70,229,0.12)] motion-reduce:hover:translate-y-0 sm:p-[26px]"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex size-11 items-center justify-center rounded-xl bg-accent-soft text-accent">
                    <tool.icon size={20} />
                  </div>
                  <ArrowRight
                    size={18}
                    className="mt-1 shrink-0 text-faint transition-transform group-hover:translate-x-0.5 group-hover:text-accent"
                  />
                </div>
                <h3 className="mt-4 font-display text-[19px] font-bold leading-snug text-ink">{tool.name}</h3>
                <p className="mt-1 text-[15px] font-medium text-ink/80">{tool.tagline}</p>
                <p className="mt-3 text-[15px] leading-relaxed text-sub">{tool.body}</p>
                {tool.note ? (
                  <div className="mt-auto pt-4">
                    <span className="inline-flex items-center rounded-full bg-[#ecfdf5] px-3 py-[3px] text-[13px] font-semibold text-good">
                      {tool.note}
                    </span>
                  </div>
                ) : null}
              </Link>
            ))}
          </div>
        </ToolSection>
      ))}
    </div>
  );
}
