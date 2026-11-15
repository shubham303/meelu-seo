"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Globe, LogOut, PanelLeftClose, PanelLeftOpen, type LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";
import { signOut, useSession } from "@/lib/session";
import { Logo } from "./logo";
import { useApi } from "@/lib/use-api";
import { SiteSwitcher } from "./site-switcher";
import { ADMIN_NAV, MAIN_NAV, SETTINGS_NAV, type NavCount, type NavItem } from "./desks";
import { useSiteSuggestions } from "./suggestions";
import { useInsights } from "./insights";
import { usePlan } from "@/features/plan/plan";

const COLLAPSED_KEY = "meelu.sidebar.collapsed";

function readCollapsed(): boolean {
  try {
    return localStorage.getItem(COLLAPSED_KEY) === "1";
  } catch {
    return false;
  }
}

export function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { data: session } = useSession();
  const { canOpen } = usePlan();
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setCollapsed(readCollapsed());
  }, []);

  const toggleCollapsed = () => {
    const next = !collapsed;
    setCollapsed(next);
    try {
      localStorage.setItem(COLLAPSED_KEY, next ? "1" : "0");
    } catch {}
  };

  const { suggestions } = useSiteSuggestions();
  const { data: insights } = useInsights();
  const { data: admin } = useApi<{ admin: boolean }>("/api/v1/admin/me");
  const counts: Record<NavCount, number> = {
    suggestions: suggestions.length,
    insights: (insights?.data ?? []).filter((i) => i.state === "new").length,
  };

  const isActive = (item: NavItem) =>
    item.exact ? pathname === item.href : pathname.startsWith(item.href);

  const linkClass = (active: boolean) =>
    cn(
      "relative flex min-h-10 items-center gap-2.5 rounded-[10px] py-2 text-sm font-medium transition-colors",
      collapsed ? "justify-center px-0" : "px-3",
      active ? "bg-accent-soft text-accent-hi" : "text-[#334155] hover:text-ink hover:bg-panel2",
    );

  const navLink = (item: NavItem) => {
    const Icon: LucideIcon = item.icon;
    const count = item.count ? counts[item.count] : 0;
    return (
      <Link key={item.href} href={item.href} title={collapsed ? item.label : undefined} className={linkClass(isActive(item))}>
        <Icon size={18} className="shrink-0" />
        {!collapsed && item.label}
        {count > 0 &&
          (collapsed ? (
            <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-accent" aria-hidden />
          ) : (
            <span
              className={cn(
                "ml-auto rounded-full px-2 text-xs font-semibold",
                item.count === "suggestions" ? "bg-accent text-white" : "bg-[#e0e7ff] text-[#3730a3]",
              )}
            >
              {count}
            </span>
          ))}
      </Link>
    );
  };

  return (
    <aside
      className={cn(
        "shrink-0 border-r border-edge bg-panel flex flex-col min-h-screen sticky top-0 max-h-screen transition-[width] duration-200",
        collapsed ? "w-14" : "w-60",
      )}
    >
      <div className={cn("border-b border-edge", collapsed ? "flex flex-col items-center gap-2 px-2 py-3" : "px-5 py-5")}>
        {collapsed ? (
          <Link href="/dashboard" title="Meelu" className="flex h-8 w-8 items-center justify-center">
            <Logo withWordmark={false} />
          </Link>
        ) : (
          <div className="flex items-start justify-between">
            <div>
              <Link href="/dashboard">
                <Logo />
              </Link>
              <p className="text-[11px] text-faint mt-1">Your website&apos;s growth team</p>
            </div>
            <button
              type="button"
              onClick={toggleCollapsed}
              title="Collapse sidebar"
              aria-label="Collapse sidebar"
              className="rounded-lg p-1.5 text-faint hover:text-ink hover:bg-panel2 transition-colors cursor-pointer"
            >
              <PanelLeftClose size={16} />
            </button>
          </div>
        )}
        {collapsed && (
          <button
            type="button"
            onClick={toggleCollapsed}
            title="Expand sidebar"
            aria-label="Expand sidebar"
            className="rounded-lg p-1.5 text-faint hover:text-ink hover:bg-panel2 transition-colors cursor-pointer"
          >
            <PanelLeftOpen size={16} />
          </button>
        )}
      </div>

      {collapsed ? (
        <div className="flex justify-center border-b border-edge py-2">
          <button
            type="button"
            onClick={toggleCollapsed}
            title="Switch website"
            aria-label="Switch website"
            className="rounded-lg p-2 text-sub hover:text-ink hover:bg-panel2 transition-colors cursor-pointer"
          >
            <Globe size={16} className="text-accent" />
          </button>
        </div>
      ) : (
        <div className="pt-3 border-b border-edge">
          <SiteSwitcher />
        </div>
      )}

      <nav className={cn("flex-1 overflow-y-auto space-y-0.5", collapsed ? "p-2" : "p-3")}>
        {MAIN_NAV.filter((item) => canOpen(item.href)).map(navLink)}
      </nav>

      <div className={cn("border-t border-edge space-y-0.5", collapsed ? "p-2" : "p-3")}>
        {navLink(SETTINGS_NAV)}
        {admin?.admin && navLink(ADMIN_NAV)}
        <button
          onClick={async () => {
            await signOut();
            router.push("/login");
          }}
          title={collapsed ? "Sign out" : undefined}
          className={cn("w-full cursor-pointer", linkClass(false))}
        >
          <LogOut size={18} className="shrink-0" />
          {!collapsed && "Sign out"}
        </button>
        {session?.user && !collapsed && (
          <p className="px-3 pt-2 text-[11px] text-faint truncate">{session.user.email}</p>
        )}
      </div>
    </aside>
  );
}
