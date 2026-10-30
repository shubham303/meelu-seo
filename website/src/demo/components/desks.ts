import {
  BarChart3,
  FileText,
  FileChartColumn,
  LayoutDashboard,
  Link,
  Link2,
  MessageCircleQuestion,
  NotebookPen,
  Search,
  Settings,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";

export interface Desk {
  id: string;
  href: string;
  label: string;
  icon: LucideIcon;
  exact?: boolean;
  blurb: string;
}

export const WEBSITE_DESKS: Desk[] = [
  {
    id: "overview",
    href: "/demo/dashboard",
    label: "Overview",
    icon: LayoutDashboard,
    exact: true,
    blurb: "What is waiting on you, and what each desk holds.",
  },
  {
    id: "technical-seo",
    href: "/demo/dashboard/site/technical-seo",
    label: "Technical SEO",
    icon: ShieldCheck,
    blurb: "Crawl health and every check that can be answered from the pages read or rendered.",
  },
  {
    id: "internal-links",
    href: "/demo/dashboard/site/structure",
    label: "Internal links",
    icon: Link2,
    blurb: "Suggested links between your pages and pillar pages that tie a topic together.",
  },
  {
    id: "seo",
    href: "/demo/dashboard/seo",
    label: "SEO",
    icon: Search,
    blurb: "How Google sees the site and what visitors do — Search Console and Analytics.",
  },
  {
    id: "backlinks",
    href: "/demo/dashboard/seo/backlinks",
    label: "Backlinks",
    icon: Link,
    blurb: "Who links to your competitors and not to you, why they link, and your own backlinks.",
  },
  {
    id: "geo",
    href: "/demo/dashboard/geo",
    label: "GEO",
    icon: MessageCircleQuestion,
    blurb: "Questions people ask AI search — whether a page answers each one, and what ChatGPT, Claude and AI Overviews cite.",
  },
  {
    id: "content",
    href: "/demo/dashboard/content",
    label: "Content",
    icon: FileText,
    blurb: "Pages for your website — keyword, internal links, title, H1 and meta description, checked on every save.",
  },
  {
    id: "analytics",
    href: "/demo/dashboard/analytics",
    label: "Analytics",
    icon: BarChart3,
    blurb: "Ask about your Search Console and Analytics data — answers with charts and evidence; keep the ones that matter as reports.",
  },
  {
    id: "reports",
    href: "/demo/dashboard/reports",
    label: "Reports",
    icon: FileChartColumn,
    blurb: "Results you asked Meelu to keep, from Analytics, SEO and Technical SEO.",
  },
  {
    id: "notes",
    href: "/demo/dashboard/notes",
    label: "Notes",
    icon: NotebookPen,
    blurb: "What you have told your coworker once. It reads these before every task.",
  },
];

export const APP_DESKS: Desk[] = [
  {
    id: "settings",
    href: "/demo/dashboard/settings",
    label: "Settings",
    icon: Settings,
    blurb: "Websites, model and connectors.",
  },
];

export const GLOBAL_HOME = "/demo/dashboard/settings";

export const WEBSITE_HOME = "/demo/dashboard";

export const SITE_ROOT = "/demo/dashboard/site";
