import {
  BarChart3,
  FileText,
  FileChartColumn,
  Globe,
  LayoutDashboard,
  MapPin,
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
}

export const WEBSITE_DESKS: Desk[] = [
  {
    id: "overview",
    href: "/dashboard",
    label: "Overview",
    icon: LayoutDashboard,
    exact: true,
    blurb: "What is waiting on you, and what each desk holds.",
  },
  {
    id: "site",
    href: "/dashboard/site",
    label: "Site",
    icon: Globe,
    blurb: "The corpus and its shape — what your pages actually say.",
  },
  {
    id: "seo",
    href: "/dashboard/seo",
    label: "SEO",
    icon: Search,
    blurb: "How Google sees the site and what visitors do — Search Console and Analytics.",
  },
  {
    id: "geo",
    href: "/dashboard/geo",
    label: "GEO",
    icon: MessageCircleQuestion,
    blurb: "Questions people ask AI search — whether a page answers each one, and what ChatGPT, Claude and AI Overviews cite.",
  },
  {
    id: "local-seo",
    href: "/dashboard/local",
    label: "Local SEO",
    icon: MapPin,
    blurb: "Where your business shows on Google Maps, who ranks above it, and what your Business Profile and reviews say.",
  },
  {
    id: "content",
    href: "/dashboard/content",
    label: "Content",
    icon: FileText,
    blurb: "Pages for your website — keyword, internal links, title, H1 and meta description, checked on every save.",
  },
  {
    id: "analytics",
    href: "/dashboard/analytics",
    label: "Analytics",
    icon: BarChart3,
    blurb: "Ask about your Search Console and Analytics data — answers with charts and evidence; keep the ones that matter as reports.",
  },
  {
    id: "reports",
    href: "/dashboard/reports",
    label: "Reports",
    icon: FileChartColumn,
    blurb: "Results you asked Meelu to keep, from Analytics, SEO and Technical SEO.",
  },
  {
    id: "notes",
    href: "/dashboard/notes",
    label: "Notes",
    icon: NotebookPen,
    blurb: "What you have told your coworker once. It reads these before every task.",
  },
];

export const APP_DESKS: Desk[] = [
  {
    id: "settings",
    href: "/dashboard/settings",
    label: "Settings",
    icon: Settings,
    blurb: "Websites, model and connectors.",
  },
];

export const GLOBAL_HOME = "/dashboard/settings";

export const WEBSITE_HOME = "/dashboard";

export const SITE_ROOT = "/dashboard/site";
