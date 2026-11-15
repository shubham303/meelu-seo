import type { Metadata } from "next";
import Link from "next/link";
import { signUpUrl } from "@/components/get-started";
import {
  Download,
  FileWarning,
  Globe2,
  ImageOff,
  Route,
  Search,
} from "lucide-react";
import { BrokenLinkChecker } from "@/components/link-check/checker-tool";
import { MAX_LINKS } from "@/lib/link-check/run";
import { MAX_PAGES } from "@/lib/seo-audit/crawl";
import {
  Definitions,
  FeatureGrid,
  Limits,
  SplitSection,
  Steps,
  ToolFaq,
  ToolHero,
  ToolNextStep,
  ToolSection,
} from "@/components/tools/layout";
import { site } from "@/lib/site";
import { pageOpenGraph } from "@/lib/open-graph";

const url = `${site.url}/tools/broken-link-checker`;

const title = "Free Broken Link Checker — Find Dead Links & 404s";
const description =
  "Find dead links, 404s and missing images on your website, see which page each one is on, and export the list to CSV without signing up.";

export const metadata: Metadata = {
  title,
  description,
  keywords: [
    "broken link checker",
    "free broken link checker",
    "dead link checker",
    "dead link finder",
    "404 checker",
    "404 error checker",
    "find broken links on website",
    "website link checker",
    "online link checker",
    "link validator",
    "broken image checker",
    "redirect checker",
    "internal link checker",
    "external link checker",
    "link rot",
    "w3c link checker alternative",
  ],
  alternates: { canonical: url },
  openGraph: pageOpenGraph({ title, description, url, type: "website" }),
};

const faqs: Array<{ q: string; a: string }> = [
  {
    q: "What is a broken link?",
    a: "A broken link no longer leads to a working page, so clicking it shows an error instead. Most often this is a 404, because the page was deleted or its address changed. Sometimes the server fails, or the domain has expired and nothing loads at all. Links break over time as other sites change, so a link that worked last year may not work now. Images and scripts break in the same way.",
  },
  {
    q: "Do broken links hurt SEO?",
    a: "Broken links to your own pages do hurt, because search engines waste time on them and link value stops flowing through your site. They also leave visitors at a dead end. Broken links to other sites matter less on their own, but a page full of them looks neglected, and readers and search engines both see that as low quality. Google does not punish you for one dead link, but the harm adds up, mostly as a worse experience for visitors and weaker links between your pages.",
  },
  {
    q: "What is a 404 error?",
    a: "A 404 is the code a server sends when a page does not exist, usually because someone deleted it, moved it without a redirect or mistyped the address. A 404 is the correct answer for an address with no page, so the code itself is not the problem. The problem is that your pages still link to it.",
  },
  {
    q: "How do I find broken links on my website?",
    a: "Use a link checker, which follows the links on your site page by page and opens each one to check the answer. It reports every link that returns an error or does not load. Google Search Console also shows 404s, but only for pages Google already knows about. A link checker also finds links Google never visited, and it tells you which page each link is on and what words it uses.",
  },
  {
    q: "How do I fix broken links?",
    a: "You either redirect them or replace them. If the page moved, add a 301 redirect from the old address to the new one so that links and rankings carry over. If the page is gone for good, point the link to the closest matching page, or remove the link if nothing fits. For a broken link to another site, find the page's new address, link to a different source, or delete the link.",
  },
  {
    q: "What is link rot?",
    a: "Link rot is the slow decay of links across the web as pages get deleted or moved and domains expire. Studies find that many links stop working within ten years, and news links and academic citations suffer most. You cannot prevent it on your own site, because the links break on the other end, so the only answer is to check your links to other sites now and then.",
  },
  {
    q: "What is the difference between a 404 and a 410?",
    a: "A 404 means the page is not found and might come back, while a 410 means someone removed it on purpose and it is not coming back. Search engines treat a 410 as a stronger signal and usually drop the page from search results faster. Use a 410 when you remove a page for good and have no replacement, and use a 301 redirect when a suitable page exists.",
  },
  {
    q: "How often should you check for broken links?",
    a: "Once a month is enough for most sites, and a small site that rarely changes can check every three months. Always check after a move, a redesign or a big content change, because that is when many links break at once. Large sites need regular checks, and so do sites with many links to other sites, since those links break without warning.",
  },
];

const highlights = [
  {
    icon: FileWarning,
    title: "404s, dead domains and server errors",
    body: "The checker opens every link instead of guessing, so it finds deleted pages, failing servers and domains that no longer exist. These links look fine until someone clicks them.",
  },
  {
    icon: Globe2,
    title: "Tells you which ones are yours",
    body: "Broken links to your own pages are urgent, while dead links to other sites can wait and be fixed together. The report keeps them apart, so you know where to start.",
  },
  {
    icon: Search,
    title: "Shows where each one lives",
    body: "Each broken link shows the pages it is on and its link text, so you can find it in your CMS without searching the whole site.",
  },
  {
    icon: ImageOff,
    title: "Broken images too",
    body: "The checker also finds images that no longer load and shows the page each one is on. Readers notice broken images first, while site owners usually notice them last.",
  },
  {
    icon: Route,
    title: "Does not cry wolf about redirects",
    body: "A link that sends people somewhere else still works, so the report lists it separately instead of counting it as broken. A redirect that ends on a dead page is broken, and the report says so.",
  },
  {
    icon: Download,
    title: "Export to CSV without signing up",
    body: "The file has one row per page, so you can use it as a to-do list. It opens in Excel, Sheets or Numbers, and you can send it to whoever does the fixing.",
  },
];

const steps = [
  {
    name: "Enter your URL",
    text: "Enter a domain, a single page or an XML sitemap. Just example.com is enough, because the checker finds robots.txt and the sitemap on its own.",
  },
  {
    name: "It reads your pages and tests every link",
    text: `The checker reads up to ${MAX_PAGES} pages and collects every link and image on them. Then it opens each one once to see whether it still works.`,
  },
  {
    name: "Fix from the list",
    text: "The report groups broken links by address and shows the pages they are on. Download the CSV and work through it, or show only the links to your own pages and start there.",
  },
];

export default function BrokenLinkCheckerPage() {
  return (
    <div>
      <ToolHero
        crumb="Broken link checker"
        title="Free broken link checker"
        intro={
          <p>
            Some link on your site leads nowhere, and your visitors find it before you
            do. Enter your address, and the checker reads up to {MAX_PAGES} pages to find
            dead links, 404s and missing images. It shows the page and link text for each
            one so you can fix it, and you do not need to sign up.
          </p>
        }
        badges={[
          "No account",
          "Internal + external",
          "Broken images",
          `${MAX_PAGES} pages per run`,
          "CSV export",
        ]}
      >
        <BrokenLinkChecker />
      </ToolHero>

      <ToolSection tone="tint" eyebrow="What you get" title="What the dead link checker finds">
        <FeatureGrid items={highlights} />
      </ToolSection>

      <ToolSection eyebrow="How it works" title="How to find broken links on your website">
        <Steps steps={steps} />
      </ToolSection>

      <SplitSection
        tone="tint"
        eyebrow="Reading the report"
        title="What each result means"
        lead={
          <p>
            Most free link checkers put everything in one pile called
            &ldquo;broken&rdquo; and leave you to work out which ones need fixing.
            This checker gives five clear answers instead.
          </p>
        }
      >
        <Definitions
          rows={[
            {
              term: "Broken",
              tone: "text-bad",
              body: "The page is gone, the site is failing or the domain no longer exists, so the link does not work. Fix it or remove it.",
            },
            {
              term: "No answer",
              tone: "text-warn",
              body: "The site did not answer in time, which often means it is slow rather than dead. Click a few yourself before you delete anything.",
            },
            {
              term: "Unverified",
              tone: "text-sub",
              body: "The other site blocked the check, usually with bot protection rather than because the page is dead. The checker leaves these out of the broken count so you do not chase links that work.",
            },
            {
              term: "Redirect",
              tone: "text-accent",
              body: "The link works, but it sends people to another address first. Tidy it up if it jumps through several addresses, but otherwise it does no harm. If it ends on a dead page, the checker marks it as broken.",
            },
            {
              term: "Working",
              tone: "text-good",
              body: "The link loaded the first time, so there is nothing to do.",
            },
          ]}
        />
      </SplitSection>

      <Limits>
        <li>
          <strong>It reads the page as delivered.</strong>{" "}
          Some links appear only after the page runs its own code, so the checker
          does not see them, and a search engine does not see them on its first look
          either.
        </li>
        <li>
          <strong>Up to {MAX_PAGES} pages and {MAX_LINKS} links per run.</strong>{" "}
          On a bigger site, the checker stops at that limit and the report tells you
          what it did not reach.
        </li>
        <li>
          <strong>It does not check jump links.</strong>{" "}
          A link to <code className="font-mono text-sm">/page#section</code> is
          checked up to the page, but the checker does not test whether that section
          still exists.
        </li>
        <li>
          <strong>No mailto or tel links.</strong> These
          links do not open a page, so there is nothing to check.
        </li>
        <li>
          <strong>No monitoring.</strong> The checker
          stores nothing, and it does not re-scan on a schedule or send alerts.
          Download the CSV if you want to keep the report.
        </li>
      </Limits>

      <ToolFaq tone="tint" faqs={faqs} />

      <ToolNextStep title="Broken links are one symptom">
        <p>
          The same scan can find more problems, such as duplicate titles and pages
          hidden from Google by mistake, and it can check whether AI tools can read
          your site. That is the{" "}
          <Link href="/tools/seo-audit">free SEO audit tool</Link>, which uses the
          same engine and runs sixty-three checks.
        </p>
        <p>
          Both are part of <Link href="/">Meelu</Link>, a web app whose AI agent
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
              name: "Meelu Free Broken Link Checker",
              url,
              applicationCategory: "BusinessApplication",
              operatingSystem: "Any",
              description,
              offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
              featureList: [
                `Crawls up to ${MAX_PAGES} pages from a domain, page or XML sitemap`,
                "Checks links to your own pages, links to other sites, and images",
                "Finds deleted pages, failing servers and domains that no longer exist",
                "Keeps links that merely blocked the check out of the broken count",
                "Lists redirects separately instead of calling them broken",
                "Shows the page each broken link sits on and the words it was linked as",
                "CSV export of broken links, all links and per-page counts",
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
              name: "How to find broken links on a website",
              description: `Crawl up to ${MAX_PAGES} pages, test every link and image, and export the dead ones to CSV.`,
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
                {
                  "@type": "ListItem",
                  position: 2,
                  name: "Broken link checker",
                  item: url,
                },
              ],
            },
          ]),
        }}
      />
    </div>
  );
}
