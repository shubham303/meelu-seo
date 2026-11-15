"use client";

import { Suspense } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Page } from "@/components/page";
import { Spinner } from "@/components/ui";
import { useApi, useCurrentSite } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { cn } from "@/lib/utils";
import { DesksTab } from "./desks-tab";
import { CONNECTION_GROUP_DESKS, ConnectionsTab } from "./connections-tab";
import { DESK_ORDER } from "@/features/desks/desk-info";
import { SiteTab } from "./site-tab";
import { PlanTab } from "./plan-tab";
import { usePlan, type PlanAccess } from "@/features/plan/plan";

type TabKey = "desks" | "connections" | "site" | "plan";

const CONNECTION_DESKS = ["seo", "analytics", "local-seo", ...CONNECTION_GROUP_DESKS];

const TABS: { key: TabKey; label: string; shown: (plan: PlanAccess) => boolean }[] = [
  { key: "desks", label: "Desks", shown: (p) => DESK_ORDER.some(p.hasDesk) },
  { key: "connections", label: "Connections", shown: (p) => CONNECTION_DESKS.some(p.hasDesk) },
  { key: "site", label: "About your site", shown: () => true },
  { key: "plan", label: "Plan", shown: () => true },
];

function SettingsBody() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const siteId = useCurrentSite();
  const { data: site } = useApi<SiteProfile>(siteId ? "/api/v1/site" : null);
  const plan = usePlan();
  const tabs = TABS.filter((t) => t.shown(plan));
  const tab: TabKey = tabs.find((t) => t.key === params.get("tab"))?.key ?? (plan.free ? "plan" : tabs[0].key);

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
          ? `Meelu set up most of this for ${site.domain}, so change only what you want.`
          : "Meelu set up most of this for you, so change only what you want."
      }
    >
      <div className="flex flex-wrap gap-1 border-b border-edge" role="tablist">
        {tabs.map((t) => (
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
