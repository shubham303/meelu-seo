import { site } from "@/lib/site";

export type FeatureSlug = "seo" | "local-seo" | "ai-search" | "social-media";

export type Feature = {
  slug: FeatureSlug;
  name: string;
  blurb: string;
  metaTitle: string;
  metaDescription: string;
  featureList: string[];
};

export const features: Feature[] = [
  {
    slug: "seo",
    name: "SEO",
    blurb: "Rankings, site health and analytics in one agent.",
    metaTitle: "AI SEO Agent: Rankings, Site Audit and Analytics | Meelu",
    metaDescription:
      "Meelu's SEO agent reads Search Console and GA4 and crawls your site the way Googlebot does. Then it finds searches you can win, pages to fix and the changes that moved your traffic.",
    featureList: [
      "Searches where you rank just below Google's first page",
      "Titles that people see but rarely click",
      "Searches split across several pages",
      "Pages that are losing clicks",
      "Competitor gaps",
      "Internal link suggestions",
      "Backlink opportunities",
      "Content writing for your own site",
      "Daily crawl and technical SEO audit",
      "Pages loaded the way Googlebot sees them on desktop and phone",
      "Search Console and GA4 history kept past 16 months",
      "Page edits matched with the clicks and visits that followed",
      "Plain-language insights and charts in chat",
    ],
  },
  {
    slug: "local-seo",
    name: "Local SEO",
    blurb: "Profile, reviews, posts and your site for local search.",
    metaTitle: "Local SEO Tool for Google Business Profile | Meelu",
    metaDescription:
      "Meelu checks your Google Business Profile against your website and helps you fix its categories and details. It also drafts review replies and Google posts, and gets your site ready for local search.",
    featureList: [
      "Google Business Profile audit",
      "Category suggestions from Google's category list",
      "Name, address, phone and hours checked against your website and social accounts",
      "Profile edits saved to Google after approval, with change history",
      "Drafted review replies, plus automatic replies if you turn them on",
      "Google posts you approve",
      "Calls, directions, website clicks and profile views",
      "The search terms that found your profile each month",
      "Local business structured data checks",
      "Review QR code",
    ],
  },
  {
    slug: "ai-search",
    name: "AI search (AEO, GEO)",
    blurb: "See what AI assistants answer and whether they cite you.",
    metaTitle: "AI Search Optimization Tool for AEO & GEO | Meelu",
    metaDescription:
      "See how ChatGPT, Claude and Google's AI Overview answer your customers' questions and whether they cite your pages. Meelu also shows what your pages are missing.",
    featureList: [
      "Track the questions people ask AI assistants",
      "ChatGPT, Claude and Google AI Overview answers",
      "Citations of your pages",
      "Point-by-point check of your closest pages",
      "AI crawler access checks",
      "A fresh check every week",
    ],
  },
  {
    slug: "social-media",
    name: "Social media",
    blurb: "Write X and LinkedIn posts and see the visits they bring.",
    metaTitle: "AI Social Media Agent for X & LinkedIn Posts | Meelu",
    metaDescription:
      "Write X and LinkedIn posts with Meelu in your own voice and publish only the text you approve. Then see which posts bring visits to your site.",
    featureList: [
      "Posts drafted with you in your own voice",
      "Publishes only the text you approve",
      "Engagement numbers for every post",
      "Posts compared with Google Analytics visits",
    ],
  },
];

export function featureUrl(slug: FeatureSlug): string {
  return `${site.url}/${slug}`;
}

export function getFeature(slug: FeatureSlug): Feature {
  const feature = features.find((f) => f.slug === slug);
  if (!feature) throw new Error(`Unknown feature ${slug}`);
  return feature;
}
