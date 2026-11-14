import {
  BarChart3,
  FileText,
  FileChartColumn,
  LayoutDashboard,
  Link,
  Link2,
  MapPin,
  MessageCircleQuestion,
  NotebookPen,
  Search,
  Megaphone,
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
    href: "/dashboard",
    label: "Overview",
    icon: LayoutDashboard,
    exact: true,
    blurb: "What is waiting on you, and what each desk holds.",
  },
  {
    id: "technical-seo",
    href: "/dashboard/technical-seo",
    label: "Technical SEO",
    icon: ShieldCheck,
    blurb: "Crawl health and every check that can be answered from the pages read or rendered.",
  },
  {
    id: "internal-links",
    href: "/dashboard/internal-links",
    label: "Internal links",
    icon: Link2,
    blurb: "Suggested links between your pages and pillar pages that tie a topic together.",
  },
  {
    id: "seo",
    href: "/dashboard/seo",
    label: "SEO",
    icon: Search,
    blurb: "How Google sees the site and what visitors do — Search Console and Analytics.",
  },
  {
    id: "backlinks",
    href: "/dashboard/backlinks",
    label: "Backlinks",
    icon: Link,
    blurb: "Who links to your competitors, or any site you check, and not to you, why they link, and your own backlinks.",
  },
  {
    id: "social",
    href: "/dashboard/social",
    label: "Social",
    icon: Megaphone,
    blurb: "Post on your own X and LinkedIn from Meelu, track each post's engagement, and see which posts bring visitors.",
  },
  {
    id: "local-seo",
    href: "/dashboard/local-seo",
    label: "Local SEO",
    icon: MapPin,
    blurb: "Your Google Business Profile: keep it complete and consistent with your site, answer reviews, post updates and get a review QR code.",
  },
  {
    id: "geo",
    href: "/dashboard/geo",
    label: "GEO",
    icon: MessageCircleQuestion,
    blurb: "Questions people ask AI search — whether a page answers each one, and what ChatGPT, Claude and AI Overviews cite.",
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

export const WEBSITE_HOME = "/dashboard";
