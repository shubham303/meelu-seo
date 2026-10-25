import {
  BarChart3,
  FileText,
  FileChartColumn,
  Globe,
  LayoutDashboard,
  MessageCircleQuestion,
  NotebookPen,
  Search,
  Settings,
  type LucideIcon,
} from "lucide-react";

export interface Desk {
  id: string;
  href: string;
  label: string;
  icon: LucideIcon;
  exact?: boolean;
  blurb: string;
  scope: "site" | "global";
}

export const WEBSITE_DESKS: Desk[] = [
  {
    id: "overview",
    href: "/demo/dashboard",
    label: "Overview",
    icon: LayoutDashboard,
    exact: true,
    blurb: "What is waiting on you, and what each desk holds.",
    scope: "site",
  },
  {
    id: "site",
    href: "/demo/dashboard/site",
    label: "Site",
    icon: Globe,
    blurb: "The corpus and its shape — what your pages actually say.",
    scope: "site",
  },
  {
    id: "seo",
    href: "/demo/dashboard/seo",
    label: "SEO",
    icon: Search,
    blurb: "How Google sees the site and what visitors do — Search Console and Analytics.",
    scope: "site",
  },
  {
    id: "geo",
    href: "/demo/dashboard/geo",
    label: "GEO",
    icon: MessageCircleQuestion,
    blurb: "Questions people ask AI search — whether a page answers each one, and what ChatGPT, Claude and AI Overviews cite.",
    scope: "site",
  },
  {
    id: "content",
    href: "/demo/dashboard/content",
    label: "Content",
    icon: FileText,
    blurb: "Pages for your website — keyword, internal links, title, H1 and meta description, checked on every save.",
    scope: "site",
  },
  {
    id: "analytics",
    href: "/demo/dashboard/analytics",
    label: "Analytics",
    icon: BarChart3,
    blurb: "Ask about your Search Console and Analytics data — answers with charts and evidence; keep the ones that matter as reports.",
    scope: "site",
  },
  {
    id: "reports",
    href: "/demo/dashboard/reports",
    label: "Reports",
    icon: FileChartColumn,
    blurb: "Results you asked Meelu to keep, from Analytics, SEO and Technical SEO.",
    scope: "site",
  },
  {
    id: "notes",
    href: "/demo/dashboard/notes",
    label: "Notes",
    icon: NotebookPen,
    blurb: "What you have told your coworker once. It reads these before every task.",
    scope: "site",
  },
];

export const APP_DESKS: Desk[] = [
  {
    id: "settings",
    href: "/demo/dashboard/settings",
    label: "Settings",
    icon: Settings,
    blurb: "Websites, model and connectors.",
    scope: "global",
  },
];

export const GLOBAL_HOME = "/demo/dashboard/settings";

export const WEBSITE_HOME = "/demo/dashboard";

export const SITE_ROOT = "/demo/dashboard/site";
