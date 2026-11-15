import {
  Activity,
  History,
  House,
  Inbox,
  Lightbulb,
  Link,
  LineChart,
  MapPin,
  PenLine,
  Search,
  Settings,
  Share2,
  ShieldCheck,
  Sparkles,
  Target,
  type LucideIcon,
} from "lucide-react";

export type NavCount = "suggestions" | "insights";

export interface NavItem {
  id: string;
  href: string;
  label: string;
  icon: LucideIcon;
  exact?: boolean;
  count?: NavCount;
}

export const MAIN_NAV: NavItem[] = [
  { id: "home", href: "/dashboard", label: "Home", icon: House, exact: true },
  { id: "suggestions", href: "/dashboard/suggestions", label: "Suggestions", icon: Inbox, count: "suggestions" },
  { id: "insights", href: "/dashboard/insights", label: "Insights", icon: Lightbulb, count: "insights" },
  { id: "agents", href: "/dashboard/agents", label: "Agent activity", icon: History },
  { id: "search", href: "/dashboard/search", label: "SEO", icon: Search },
  { id: "competitors", href: "/dashboard/competitors", label: "Competitors", icon: Target },
  { id: "traffic", href: "/dashboard/traffic", label: "Traffic", icon: LineChart },
  { id: "site-health", href: "/dashboard/site-health", label: "Site health", icon: Activity },
  { id: "backlinks", href: "/dashboard/backlinks", label: "Backlinks", icon: Link },
  { id: "ai-search", href: "/dashboard/ai-search", label: "AI search", icon: Sparkles },
  { id: "local", href: "/dashboard/local", label: "Local", icon: MapPin },
  { id: "content", href: "/dashboard/content", label: "Content", icon: PenLine },
  { id: "social", href: "/dashboard/social", label: "Social", icon: Share2 },
];

export const SETTINGS_NAV: NavItem = {
  id: "settings",
  href: "/dashboard/settings",
  label: "Settings",
  icon: Settings,
};

export const ADMIN_NAV: NavItem = {
  id: "admin",
  href: "/dashboard/admin",
  label: "Admin",
  icon: ShieldCheck,
};

export const WEBSITE_HOME = "/dashboard";

export type DeskId =
  | "seo"
  | "technical-seo"
  | "internal-links"
  | "analytics"
  | "backlinks"
  | "geo"
  | "local-seo"
  | "social";

export const DESK_LABEL: Record<DeskId, string> = {
  seo: "SEO",
  "technical-seo": "Technical SEO",
  "internal-links": "Internal links",
  analytics: "Analytics",
  backlinks: "Backlinks",
  geo: "AI search",
  "local-seo": "Local SEO",
  social: "Social",
};

export const DESK_COLOR: Record<DeskId, string> = {
  seo: "#4f46e5",
  "technical-seo": "#ef4444",
  "internal-links": "#10b981",
  analytics: "#0ea5e9",
  backlinks: "#f59e0b",
  geo: "#8b5cf6",
  "local-seo": "#06b6d4",
  social: "#ec4899",
};

export const DESK_ASK_ACTION: Record<DeskId, string> = {
  seo: "ask-seo",
  "technical-seo": "ask-technical-seo",
  "internal-links": "ask-internal-links",
  analytics: "ask-analytics",
  backlinks: "ask-backlinks",
  geo: "ask-geo",
  "local-seo": "ask-local-seo",
  social: "ask-social",
};

export const CONNECTIONS_HREF = "/dashboard/settings?tab=connections";
