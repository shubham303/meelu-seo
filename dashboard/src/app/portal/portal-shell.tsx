"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FileText, Home, LogOut, Upload } from "lucide-react";
import { Logo } from "@/components/logo";
import { signOut } from "@/lib/session";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import type { PortalMe } from "./portal-data";

const NAV = [
  { href: "/portal", label: "Home", icon: Home, exact: true },
  { href: "/portal/reports", label: "Reports", icon: FileText, exact: false },
  { href: "/portal/files", label: "Send us files", icon: Upload, exact: false },
];

export function PortalShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { data: me } = useApi<PortalMe>("/api/v1/portal/me");

  return (
    <div className="flex min-h-screen flex-wrap bg-bg text-ink">
      <nav
        aria-label="Main"
        className="flex max-w-full flex-[1_1_232px] flex-col gap-6 border-r border-edge bg-panel px-4 py-6 md:max-w-[260px]"
      >
        <Link href="/portal" className="px-2">
          <Logo size={24} />
        </Link>
        {me?.website && (
          <div className="flex flex-col gap-0.5 rounded-xl border border-edge bg-bg p-3">
            <span className="text-xs text-faint">Website</span>
            <span className="truncate text-[15px] font-semibold">{me.website}</span>
          </div>
        )}
        <div className="flex flex-col gap-1">
          {NAV.map((n) => {
            const on = n.exact ? pathname === n.href : pathname.startsWith(n.href);
            const Icon = n.icon;
            return (
              <Link
                key={n.href}
                href={n.href}
                aria-current={on ? "page" : undefined}
                className={cn(
                  "flex min-h-11 items-center gap-3 rounded-[10px] px-3 text-[15px] transition-colors",
                  on ? "bg-accent-soft font-semibold text-accent-hi" : "font-medium text-sub hover:bg-panel2",
                )}
              >
                <Icon size={18} aria-hidden />
                {n.label}
              </Link>
            );
          })}
        </div>
        <div className="mt-auto flex flex-col gap-3 rounded-xl bg-panel2 p-3.5">
          <span className="text-xs text-faint">Questions? Write to your SEO team</span>
          <a href="mailto:hello@meelu.tech" className="text-sm font-semibold text-accent hover:text-accent-hi">
            hello@meelu.tech
          </a>
          {me && <span className="truncate text-xs text-faint">Signed in as {me.email}</span>}
          <button
            type="button"
            onClick={() => void signOut()}
            className="inline-flex cursor-pointer items-center gap-2 self-start text-sm text-sub hover:text-ink"
          >
            <LogOut size={15} aria-hidden /> Sign out
          </button>
        </div>
      </nav>
      <main className="min-w-0 flex-[999_1_560px] px-5 pt-9 pb-14 sm:px-10">{children}</main>
    </div>
  );
}
