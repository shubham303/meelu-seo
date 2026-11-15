import type { NextConfig } from "next";
import { createMDX } from "fumadocs-mdx/next";

const retiredPosts = [
  "crm-lead-analysis",
  "csv-upload-vs-analytics-engine",
  "email-marketing-analysis",
  "ga4-search-console-analysis",
  "hotel-booking-analysis",
  "how-to-analyze-any-data-with-ai",
  "introducing-meelu-analytics",
  "paid-ads-analysis",
  "real-estate-analysis",
  "saas-churn-analysis",
  "shopify-store-analysis",
  "small-business-expense-analysis",
];

const retiredUseCases: Record<string, string> = {
  seo: "/seo",
  "ai-search": "/ai-search",
  "technical-seo": "/seo",
  "internal-links": "/seo",
  "content-writing": "/seo",
  "data-analysis": "/seo",
};

const local = process.env.NODE_ENV === "development";
const docsUrl =
  process.env.NEXT_PUBLIC_DOCS_URL ??
  (local ? "http://docs.localhost:3001" : "https://docs.meelu.tech");
const onDocsHost = [
  { type: "host" as const, value: new URL(docsUrl).hostname },
];
const siteUrl =
  process.env.NEXT_PUBLIC_SITE_URL ??
  (local ? "http://localhost:3001" : "https://www.meelu.tech");
const docsPage = "/docs/:path(.*)";

const nextConfig: NextConfig = {
  output: "standalone",
  allowedDevOrigins: ["docs.localhost"],
  experimental: {
    inlineCss: true,
    globalNotFound: true,
  },
  async rewrites() {
    return {
      beforeFiles: [
        { source: "/", has: onDocsHost, destination: "/docs/" },
        {
          source: "/robots.txt",
          has: onDocsHost,
          destination: "/docs/robots.txt",
        },
        {
          source: "/sitemap.xml",
          has: onDocsHost,
          destination: "/docs/sitemap.xml",
        },
        {
          source:
            "/:path((?!_next/|api/|docs/|icon|apple-icon|favicon|manifest|opengraph-image|twitter-image)[^.]*)",
          has: onDocsHost,
          destination: "/docs/:path",
        },
      ],
      afterFiles: [],
      fallback: [],
    };
  },
  async redirects() {
    return [
      {
        source: "/docs/self-hosting",
        destination: `${siteUrl}/pricing`,
        permanent: true,
      },
      {
        source: "/self-hosting",
        has: onDocsHost,
        destination: `${siteUrl}/pricing`,
        permanent: true,
      },
      {
        source: "/concepts/credits",
        has: onDocsHost,
        destination: "/concepts/plans",
        permanent: true,
      },
      { source: "/docs", has: onDocsHost, destination: "/", permanent: true },
      {
        source: docsPage,
        has: onDocsHost,
        destination: "/:path",
        permanent: true,
      },
      {
        source: "/docs",
        missing: onDocsHost,
        destination: docsUrl,
        permanent: true,
      },
      {
        source: docsPage,
        missing: onDocsHost,
        destination: `${docsUrl}/:path`,
        permanent: true,
      },
      {
        source: "/:path*",
        has: [{ type: "host", value: "meelu.tech" }],
        destination: "https://www.meelu.tech/:path*",
        permanent: true,
      },
      ...retiredPosts.map((slug) => ({
        source: `/blog/${slug}`,
        destination: "/blog/analyze-tabular-data-with-meelu-analytics-mcp",
        permanent: true,
      })),
      {
        source: "/download",
        destination: `${process.env.NEXT_PUBLIC_APP_URL ?? (local ? "http://localhost:3000" : "https://ui.meelu.tech")}/signup`,
        permanent: false,
      },
      ...Object.entries(retiredUseCases).map(([slug, destination]) => ({
        source: `/use-cases/${slug}`,
        destination,
        permanent: true,
      })),
      { source: "/use-cases/:path*", destination: "/", permanent: true },
      { source: "/technical-seo", destination: "/seo", permanent: true },
      { source: "/seo-analytics", destination: "/seo", permanent: true },
      {
        source: "/open-source/:path*",
        destination: "/blog/analyze-tabular-data-with-meelu-analytics-mcp",
        permanent: true,
      },
    ];
  },
};

const withMDX = createMDX();

export default withMDX(nextConfig);
