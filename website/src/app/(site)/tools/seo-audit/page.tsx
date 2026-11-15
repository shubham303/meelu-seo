import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  Bot,
  Download,
  FileSearch,
  Gauge,
  Link2,
  ShieldCheck,
} from "lucide-react";
import { AuditTool } from "@/components/seo-audit/audit-tool";
import { CATEGORY_LABEL } from "@/components/seo-audit/shared";
import { CHECK_TOTAL, catalogByCategory } from "@/lib/seo-audit/catalog";
import { MAX_PAGES } from "@/lib/seo-audit/audit";
import {
  FeatureGrid,
  Limits,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/seo-audit`;

const title = "Free SEO Audit Tool & Website SEO Checker";
const description =
  "Enter your website address to see what stops your pages from showing up in Google, such as missing titles, broken links and hidden pages, and learn what to fix first.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "free seo audit tool",
    "seo checker",
    "website seo checker",
    "technical seo audit",
    "site audit tool",
    "seo analyzer",
    "on-page seo checker",
    "seo crawler online",
    "broken link checker",
    "meta tag checker",
    "robots.txt tester",
    "xml sitemap checker",
    "canonical tag checker",
    "hreflang checker",
    "schema markup checker",
    "screaming frog alternative",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({
    title,
    description,
    url,
    type: "website",
  }),
};

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "What is a technical SEO audit?",
    a: "A technical SEO audit checks whether a search engine can read and index your pages, so it looks at how the site works rather than at the words. It covers robots.txt rules, status codes, redirects, canonical tags, sitemaps, headings, structured data and internal links. You get a list of the problems that stop pages from ranking, with the worst ones first.",
  },
  {
    q: "What should an SEO audit include?",
    a: "A complete audit covers five areas. The first is crawling and indexing, which decide whether a page can appear in Google at all. The second is the page itself, meaning its title, meta description, headings and text. The third is site structure, which covers internal links, URLs, redirects and orphan pages. The fourth is the tags that machines read, such as canonicals, hreflang, structured data and Open Graph tags. The fifth is speed, which means how fast the server answers and how the page behaves once it loads.",
  },
  {
    q: "How often should you audit a website?",
    a: "Audit your site once a month, or at least once a quarter if it does not change much. Always run an audit after a redesign, a domain move, a CMS upgrade or a platform change, because those changes often break canonicals, redirects and robots.txt rules. You cannot see these problems on screen, but they can cost you a lot of search traffic, so it pays to check for them.",
  },
  {
    q: "What is the difference between technical SEO and on-page SEO?",
    a: "Technical SEO is about access, which means whether a crawler can reach, read and index the page. On-page SEO is about relevance, which means whether the title, text and tags match what someone searched for. Do the technical work first, because the best page on the internet earns nothing if a robots.txt rule hides it.",
  },
  {
    q: "What are the most common technical SEO problems?",
    a: "The same problems come up again and again: missing or repeated title tags, pages blocked by robots.txt or a stray noindex tag, and canonical tags that point to the wrong URL. Site moves often leave redirect chains behind, internal links break, and some pages end up in no sitemap and no menu. Most of these come from a change that was made for another reason, and none of them warn you when they happen.",
  },
  {
    q: "What is a canonical tag and when do you need one?",
    a: "A canonical tag tells a search engine which URL is the real one when several URLs show the same content. You need one when the same content lives at more than one address, for example through tracking links, print versions, filtered category pages or one article under two paths. Without the tag, the search engine picks a URL for you, and it often picks the wrong one.",
  },
  {
    q: "How do you check whether Google can index a page?",
    a: "Check four things in order. First, make sure robots.txt allows the URL. Second, make sure the server returns a 200 code rather than a redirect or an error. Third, look for a noindex rule in the page's HTML or headers. Fourth, check that the canonical tag points to the page itself. If all four pass, Google can index the page. If it is still missing from Google, the cause is not technical: Google may not have found it yet, or it may think the page is low quality.",
  },
  {
    q: "Should you let AI crawlers access your site?",
    a: "This is really two separate choices. Search crawlers such as OAI-SearchBot, PerplexityBot and Claude-SearchBot decide whether AI answers can cite your pages, so blocking them leaves you out of those answers. Training crawlers only collect data to train AI models and give you nothing back directly. Many sites allow the first group and block the second, which robots.txt lets you do with one rule per crawler.",
  },
];

const highlights = [
  {
    icon: FileSearch,
    title: "Tells you what is holding your pages back",
    body: `${CHECK_TOTAL} checks look at your titles, descriptions, headings and the tags Google reads. Each problem names the page it is on and tells you what to change.`,
  },
  {
    icon: Link2,
    title: "Finds the links that stopped working",
    body: "It finds broken internal links, redirects that point to other redirects, and pages that nothing on your site links to. Visitors and Google both run into these problems, yet they usually go unnoticed.",
  },
  {
    icon: Bot,
    title: "Shows whether AI search can read you",
    body: "It checks whether your site lets in the crawlers behind ChatGPT, Claude, Perplexity and Google's AI answers. If AI answers leave you out, that should be your choice and not an accident.",
  },
  {
    icon: ShieldCheck,
    title: "Says why a page could not be read",
    body: "A page may be blocked by robots.txt, refused by the server, stopped by a security check, or never answered at all. The audit names the cause in plain words, because the same cause stops Google too.",
  },
  {
    icon: Download,
    title: "Export to CSV without signing up",
    body: "Download the whole list of issues to open in Excel or Sheets, or send it to the person who will fix them.",
  },
  {
    icon: Gauge,
    title: "Done in under a minute",
    body: "Enter an address and watch it work. You do not need an account, and you never wait in a queue.",
  },
];

const steps = [
  {
    name: "Enter your website address",
    text: "Enter a domain, a single page or a sitemap link. Just example.com is enough, because the audit finds the rest of your pages on its own.",
  },
  {
    name: "Watch it read your pages",
    text: "The audit reads your pages the way Google does, but slowly enough that it never puts load on your server. You can watch its progress as it goes.",
  },
  {
    name: "Fix the top of the list",
    text: "The worst problems come first, and each one shows the page and how to fix it. Download the CSV to work through them.",
  },
];

export default function SeoAuditPage() {
  const catalog = catalogByCategory();

  return (
    <div>
      <ToolHero
        crumb="SEO audit"
        title="Free SEO audit tool"
        intro={
          <p>
            Your pages do not show up in Google, and you cannot see why. Enter
            your website address, and this free SEO checker reads your pages the
            way Google does. Then it lists what is wrong and what to fix first,
            and you do not need to sign up.
          </p>
        }
        badges={[
          "No account",
          "No card",
          "Ranked worst first",
          "CSV export",
          "Whole site or one page",
        ]}
      >
        <AuditTool />
      </ToolHero>

      <ToolSection tone="tint" eyebrow="What you get" title="What this website SEO checker does">
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to run a technical SEO audit">
        <Steps steps={steps} />
      </ToolSection>

      <ToolSection
        id="checks"
        tone="tint"
        eyebrow={`${CHECK_TOTAL} checks`}
        title="Everything it checks"
        lead={
          <p>
            Here is the whole list, grouped in the order you would work through it.
            We hold nothing back for a paid plan, so this is everything you get.
          </p>
        }
      >
        <div className="gap-4 md:columns-2 lg:columns-3">
          {catalog.map(({ category, checks }) => (
            <div
              key={category}
              className="mb-4 break-inside-avoid rounded-[20px] border border-edge bg-white p-[22px] sm:p-[26px]"
            >
              <h3 className="font-display text-[19px] font-bold text-ink">
                {CATEGORY_LABEL[category]}
              </h3>
              <ul className="mt-3">
                {checks.map((check) => (
                  <li
                    key={`${check.scope}-${check.id}`}
                    className="flex items-start gap-2.5 border-t border-edge/70 py-2.5 text-[15px] first:border-t-0"
                  >
                    <span
                      className={`mt-2 size-2 shrink-0 rounded-full ${
                        check.severity === "critical"
                          ? "bg-bad"
                          : check.severity === "high"
                            ? "bg-warn"
                            : check.severity === "medium"
                              ? "bg-accent"
                              : "bg-faint"
                      }`}
                      title={check.severity}
                    />
                    <span className="text-ink/90">{check.label}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </ToolSection>

      <Limits
        lead={
          <p>
            Free SEO checkers often hide their limits, which makes their reports
            harder to trust. Here are ours.
          </p>
        }
      >
        <li>
          <strong>No JavaScript rendering.</strong> It
          reads the HTML your server sends, so any content that only appears
          after JavaScript runs in the browser is reported as missing. That is
          useful to know too.
        </li>
        <li>
          <strong>No Core Web Vitals.</strong> It
          measures how fast your server answers, but not LCP, INP or CLS,
          because those need a real browser on a real device.
        </li>
        <li>
          <strong>No backlinks or rankings.</strong>{" "}
          Those need a large index of the whole web, and this audit only reads
          your own pages.
        </li>
        <li>
          <strong>{MAX_PAGES} pages, and it says so.</strong>{" "}
          Some checks, such as orphan pages, pages missing from the sitemap and
          crawl depth, need every link on the site. On a larger site the audit
          skips them instead of guessing from a partial crawl.
        </li>
        <li>
          <strong>A link, not a history.</strong> Each
          report gets a private link you can share, but the tool does not track
          changes between runs. Download the CSV if you want the raw rows.
        </li>
      </Limits>

      <ToolFaq tone="tint" faqs={faqs} />

      <ToolNextStep title="This is one page of a bigger idea">
        <p>
          The crawler behind this tool is part of <Link href="/">Meelu</Link>, a web
          app with an AI marketing agent. The agent crawls your site, audits every
          page and suggests fixes, and you decide what actually changes.
        </p>
        <p>
          We are still building it in the open. <a href={signUpUrl}>Get started</a>{" "}
          or read how the audit thinks on the <Link href="/blog">blog</Link>.
        </p>
      </ToolNextStep>

      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify([
            {
              "@context": "https://schema.org",
              "@type": "WebApplication",
              name: "Meelu Free SEO Audit Tool",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                `Crawls up to ${MAX_PAGES} URLs from a domain, page or XML sitemap`,
                `${CHECK_TOTAL} technical and on-page SEO checks`,
                "Finds broken internal links and redirect chains",
                "Flags missing or duplicated titles and descriptions",
                "Tells you which pages are accidentally hidden from Google",
                "Checks the tags search engines read about your pages",
                "Shows whether AI search crawlers are allowed on your site",
                "CSV export of every issue, ranked worst first",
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
              name: "How to run a free technical SEO audit",
              description:
                "Enter your website address to see what stops your pages from showing up in search, then export the list of fixes to CSV.",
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
                {
                  "@type": "ListItem",
                  position: 1,
                  name: "Free tools",
                  item: `${site.url}/tools`,
                },
                { "@type": "ListItem", position: 2, name: "SEO audit tool", item: url },
              ],
            },
          ]),
        }}
      />
    </div>
  );
}
