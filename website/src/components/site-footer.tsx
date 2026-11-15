import Link from "next/link";
import { site } from "@/lib/site";
import { Logo } from "@/components/logo";
import { featuredOn } from "@/lib/featured-on";
import { features } from "@/lib/features";
import { listComparisons } from "@/lib/alternatives";
import { signUpUrl } from "@/components/get-started";

type FooterLink = { label: string; href: string };
type FooterColumn = { title: string; links: FooterLink[] };

const SHOWN_COMPARISONS = 8;

const promises = [
  "Reads your data with Google's official APIs",
  "Nothing changes on your site without you",
  "Every suggestion shows its proof",
];

const tools: FooterLink[] = [
  { label: "Free SEO audit", href: "/tools/seo-audit" },
  { label: "Broken link checker", href: "/tools/broken-link-checker" },
  { label: "Keyword clustering tool", href: "/tools/keyword-clustering-tool" },
  { label: "Readability checker", href: "/tools/readability-checker" },
  { label: "Similarity checker", href: "/tools/similarity-checker" },
  { label: "AI content detector", href: "/tools/ai-content-detector" },
  { label: "Review sentiment analysis", href: "/tools/review-sentiment-analyzer" },
];

function columns(): FooterColumn[] {
  const comparisons = listComparisons();
  return [
    {
      title: "Features",
      links: features.map((feature) => ({ label: feature.name, href: `/${feature.slug}` })),
    },
    { title: "Free tools", links: tools },
    {
      title: "Compare",
      links: [
        ...comparisons
          .slice(0, SHOWN_COMPARISONS)
          .map((c) => ({ label: `${c.competitor} alternative`, href: `/alternatives/${c.slug}` })),
        ...(comparisons.length > SHOWN_COMPARISONS ? [{ label: "All comparisons", href: "/alternatives" }] : []),
      ],
    },
    {
      title: "Resources",
      links: [
        { label: "Docs", href: site.docsUrl },
        { label: "Blog", href: "/blog" },
        { label: "Case studies", href: "/case-studies" },
        { label: "FAQ", href: `${site.docsUrl}/faq` },
        { label: "RSS", href: "/rss.xml" },
      ],
    },
    {
      title: "Company",
      links: [
        { label: "Start free", href: signUpUrl },
        { label: "Pricing", href: "/pricing" },
        { label: "For agencies", href: "/agency" },
        { label: site.email, href: `mailto:${site.email}` },
        { label: `@${site.twitter.replace(/^https?:\/\/(www\.)?(x|twitter)\.com\//, "")} on X`, href: site.twitter },
      ],
    },
    {
      title: "Legal",
      links: [
        { label: "Privacy policy", href: "/privacy" },
        { label: "Terms", href: "/terms" },
      ],
    },
  ];
}

export function SiteFooter() {
  return (
    <footer className="border-t border-edge bg-bg">
      <div className="mx-auto w-full max-w-[1200px] px-4 pb-10 pt-14 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-8 border-b border-edge pb-10">
          <div className="max-w-[320px]">
            <Link href="/" aria-label="Meelu home">
              <Logo size={22} />
            </Link>
            <p className="mt-3 text-[15px] text-sub">{site.tagline}.</p>
          </div>
          <ul className="flex flex-col gap-2.5 text-sm text-sub">
            {promises.map((promise) => (
              <li key={promise} className="flex items-center gap-2">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.5" className="flex-none text-accent" aria-hidden>
                  <path d="M5 12l5 5L20 7" />
                </svg>
                {promise}
              </li>
            ))}
          </ul>
        </div>

        <nav
          aria-label="Footer"
          className="grid grid-cols-2 gap-x-6 gap-y-10 py-10 sm:grid-cols-3 lg:grid-cols-6"
        >
          {columns().map((column) => (
            <div key={column.title}>
              <h2 className="mb-4 text-xs font-semibold uppercase tracking-[0.08em] text-ink">{column.title}</h2>
              <ul className="flex flex-col gap-2.5 text-sm text-sub">
                {column.links.map((link) => (
                  <li key={link.href}>
                    <Link href={link.href} className="transition-colors hover:text-ink">
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>

        {featuredOn.length > 0 && (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-3 border-t border-edge py-6 text-xs text-sub">
            <span>Featured on</span>
            {featuredOn.map((entry) => (
              <a key={entry.href} href={entry.href} target="_blank" className="transition-colors hover:text-ink">
                {entry.badge ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={entry.badge.src}
                    alt={`Featured on ${entry.name}`}
                    width={entry.badge.width}
                    height={entry.badge.height}
                    className="h-8 w-auto"
                    loading="lazy"
                  />
                ) : (
                  entry.name
                )}
              </a>
            ))}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-edge pt-6 text-xs text-faint">
          <span>
            © {new Date().getFullYear()} {site.name}
          </span>
          <span className="flex items-center gap-4">
            <a
              href={site.twitter}
              target="_blank"
              rel="noopener"
              aria-label="Meelu on X"
              className="inline-flex size-8 items-center justify-center rounded-full border border-edge bg-white transition-colors hover:border-ink"
            >
              <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" className="text-ink" aria-hidden>
                <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
              </svg>
            </a>
          </span>
        </div>
      </div>
    </footer>
  );
}
