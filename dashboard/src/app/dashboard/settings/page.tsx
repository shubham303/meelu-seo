"use client";

import { Suspense } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Page } from "@/components/page";
import { Spinner } from "@/components/ui";
import { useApi, useCurrentSite } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { cn } from "@/lib/utils";
import { DesksTab } from "./desks-tab";
import { ConnectionsTab } from "./connections-tab";
import { AiTab } from "./ai-tab";
import { SiteTab } from "./site-tab";
import { PlanTab } from "./plan-tab";

const TABS = [
  { key: "desks", label: "Desks" },
  { key: "connections", label: "Connections" },
  { key: "ai", label: "AI model" },
  { key: "site", label: "About your site" },
  { key: "plan", label: "Plan & credits" },
] as const;

type TabKey = (typeof TABS)[number]["key"];

function SettingsBody() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const siteId = useCurrentSite();
  const { data: site } = useApi<SiteProfile>(siteId ? "/api/v1/site" : null);
  const tab: TabKey = TABS.find((t) => t.key === params.get("tab"))?.key ?? "desks";

  const pick = (key: TabKey) => {
    const next = new URLSearchParams(params.toString());
    next.set("tab", key);
    router.replace(`${pathname}?${next}`, { scroll: false });
  };

  return (
    <Page
      title="Settings"
      subtitle={
        site
          ? `For ${site.domain}. Most of this was set up for you — change only what you want.`
          : "Most of this was set up for you — change only what you want."
      }
    >
      <div className="flex flex-wrap gap-1 border-b border-edge" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={tab === t.key}
            onClick={() => pick(t.key)}
            className={cn(
              "-mb-px min-h-11 cursor-pointer border-b-2 px-3.5 text-sm font-semibold transition-colors",
              tab === t.key ? "border-accent text-accent-hi" : "border-transparent text-faint hover:text-ink",
            )}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tab === "desks" && <DesksTab domain={site?.domain ?? null} />}
      {tab === "connections" && <ConnectionsTab />}
      {tab === "ai" && <AiTab />}
      {tab === "site" && <SiteTab />}
      {tab === "plan" && <PlanTab />}
    </Page>
  );
}

export default function SettingsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <SettingsBody />
    </Suspense>
  );
}
