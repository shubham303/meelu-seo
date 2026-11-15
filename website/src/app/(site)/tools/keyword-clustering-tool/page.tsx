import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  BarChart3,
  Download,
  Filter,
  GitFork,
  Layers,
  ScanSearch,
} from "lucide-react";
import { KeywordClusterTool } from "@/components/keyword-clusters/cluster-tool";
import { CLUSTER_LIMITS } from "@/lib/keyword-clusters/limits";
import {
  FeatureGrid,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/keyword-clustering-tool`;

const title = "Free Keyword Clustering Tool: Group Keywords by Search Intent";
const description =
  "Enter a few seed keywords and this free keyword clustering tool groups the related searches by search intent, checks each cluster against Google's top 10 and shows its real search volume.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "keyword clustering tool",
    "free keyword clustering tool",
    "keyword grouping tool",
    "ai seo tool",
    "keyword clustering",
    "search intent clustering",
    "serp keyword clustering",
    "keyword cluster generator",
    "group keywords by intent",
    "topic clusters seo",
    "keyword cannibalization",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({ title, description, url, type: "website" }),
};

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "What is keyword clustering?",
    a: "Keyword clustering groups together the searches that one page can answer. Instead of writing one page per keyword, you write one page per cluster that covers every phrase in it. A good cluster holds searches with the same intent, so one page can serve everyone who types any of them.",
  },
  {
    q: "How is this different from SERP-based clustering?",
    a: "SERP clustering groups keywords when Google shows the same pages for them, which works most of the time. But a small search can borrow the results of a bigger one that uses the same words, so 'light blue glasses' shows the same top results as 'blue light glasses' even though the searchers want different things. This tool splits by intent first, then uses Google's results as evidence and flags the cases where the two disagree.",
  },
  {
    q: "What does the SERP overlap number mean?",
    a: "It counts how many top-10 results two keywords share, after the tool removes tracking codes from the URLs. Four or more shared URLs means Google treats the two searches alike today, while one or none means Google treats them as different. The number shows how Google ranks pages today rather than what the searcher wants, so read it next to the intent label.",
  },
  {
    q: "Why does the tool show CPC and not keyword difficulty?",
    a: "CPC is what advertisers really pay for a click, so it shows how much a search is worth in the real market. Difficulty scores are each tool's own guess, and different tools give different scores. This tool ranks clusters by real searches and shows the CPC next to them.",
  },
  {
    q: "Is the tool free? What are the limits?",
    a: `Yes, and you do not need to sign up. Each run takes up to ${CLUSTER_LIMITS.maxSeeds} seed keywords, groups up to ${CLUSTER_LIMITS.maxKeywords} related keywords and checks up to ${CLUSTER_LIMITS.maxSerpCalls} Google results pages. Because we pay for the keyword data and the search results, the tool runs ${CLUSTER_LIMITS.dailyRuns} times a day in total, shared by everyone, and the count resets at midnight UTC.`,
  },
];

const highlights = [
  {
    icon: GitFork,
    title: "Splits by intent, not by words",
    body: "When keywords share a core word, a language model splits them by what the searcher wants. It may split too much, but it never merges two different intents.",
  },
  {
    icon: ScanSearch,
    title: "Checked against Google's top 10",
    body: "The tool checks the biggest clusters against live Google results and removes tracking codes before it counts shared URLs, so the overlap is real.",
  },
  {
    icon: BarChart3,
    title: "Real per-phrase volume",
    body: "Google Ads gives one number for phrases that use the same words in a different order, while clickstream volume shows how often people type each exact phrase. The tool flags every merged number.",
  },
  {
    icon: Filter,
    title: "Removes noise you can see",
    body: "The tool removes phrases with few searches and keywords that drift away from your seed, and it lists everything it removed so you can put back anything the filters got wrong.",
  },
  {
    icon: Layers,
    title: "One cluster, one page",
    body: "Each cluster suggests one page and shows its keywords, intent, real searches, Ads volume and CPC, so you can decide which pages to write.",
  },
  {
    icon: Download,
    title: "Export to CSV without signing up",
    body: "The file has one row per keyword with its cluster, intent, both volumes, CPC and any flags, and it opens in Excel, Sheets or Numbers.",
  },
];

const steps = [
  {
    name: "Enter seed keywords",
    text: `Enter up to ${CLUSTER_LIMITS.maxSeeds} seed keywords. The tool stays focused on them rather than trying to find every keyword your business could target.`,
  },
  {
    name: "It finds, filters and groups",
    text: "The tool turns each seed into a list of related searches and drops the ones with few searches or little to do with their seed. It groups the rest by core keyword, then splits each group by what the searcher wants.",
  },
  {
    name: "Review the evidence and decide",
    text: "Each cluster shows Google's overlap and real search volume, with flags where the evidence disagrees. Keep, merge or split the clusters, then export the CSV.",
  },
];

export default function KeywordClusteringToolPage() {
  return (
    <div>
      <ToolHero
        crumb="Keyword clustering tool"
        title="Free keyword clustering tool"
        intro={
          <p>
            This is a free AI SEO tool for keyword clustering. Enter up to{" "}
            {CLUSTER_LIMITS.maxSeeds} seed keywords and it finds related searches, removes the
            noise and groups the rest by search intent. Each cluster is one page you could write,
            and it shows its real search volume and CPC. The tool checks every cluster against
            Google&rsquo;s top 10 and flags the ones where the evidence disagrees, and you can
            export the results as a CSV.
          </p>
        }
        badges={[
          "No account",
          "Intent split by an LLM",
          "Live Google top 10",
          "Clickstream volume",
          "CSV export",
        ]}
      >
        <KeywordClusterTool />
      </ToolHero>

      <ToolSection tone="tint" eyebrow="What you get" title="What the keyword grouping tool does">
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to cluster keywords by search intent">
        <Steps steps={steps} />
      </ToolSection>

      <ToolFaq tone="tint" faqs={faqs} />

      <ToolNextStep title="Clusters are where content planning starts">
        <p>
          Once you know which pages to write, check the pages you already have with the{" "}
          <Link href="/tools/seo-audit">free SEO audit tool</Link> and compare your drafts with
          competitors using the{" "}
          <Link href="/tools/similarity-checker">similarity checker</Link>.
        </p>
        <p>
          All of them are pieces of <Link href="/">Meelu</Link>, a web app whose AI agent
          suggests what to do with your site while you make the decisions.{" "}
          <a href={signUpUrl}>Get started</a>.
        </p>
      </ToolNextStep>

      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify([
            {
              "@context": "https://schema.org",
              "@type": "WebApplication",
              name: "Meelu Free Keyword Clustering Tool",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                "Expands seed keywords into related searches",
                "Removes low-volume and off-topic keywords",
                "Groups keywords by core keyword and splits each group by search intent",
                "Checks clusters against Google's organic top 10",
                "Shows Google Ads volume, clickstream volume and CPC",
                "Flags clusters where SERP overlap and intent disagree",
                "CSV export",
              ],
              publisher: { "@type": "Organization", name: site.name, url: site.url },
            },
            {
              "@context": "https://schema.org",
              "@type": "FAQPage",
              mainEntity: faqs.map((faq) => ({
                "@type": "Question",
                name: faq.q,
                acceptedAnswer: { "@type": "Answer", text: faq.a },
              })),
            },
            {
              "@context": "https://schema.org",
              "@type": "HowTo",
              name: "How to cluster keywords by search intent",
              step: steps.map((step, i) => ({
                "@type": "HowToStep",
                position: i + 1,
                name: step.name,
                text: step.text,
              })),
            },
            {
              "@context": "https://schema.org",
              "@type": "BreadcrumbList",
              itemListElement: [
                { "@type": "ListItem", position: 1, name: "Free tools", item: `${site.url}/tools` },
                { "@type": "ListItem", position: 2, name: "Keyword clustering tool", item: url },
              ],
            },
          ]),
        }}
      />
    </div>
  );
}
