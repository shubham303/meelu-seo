"use client";

import { useState } from "react";
import { DESK_LABEL, type DeskId } from "@/components/desks";
import { Spinner } from "@/components/ui";
import { cn } from "@/lib/utils";
import { AdminPage, Pager, Pill, Stat, StatRow, TD, TH, useOffsetPage, when } from "../admin-shared";

interface AdminSite {
  id: string;
  domain: string;
  name: string;
  ownerEmail: string;
  createdAt: string;
  lastCrawledAt?: string | null;
  desks: string[];
  recentRuns: number;
  lastRunAt?: string | null;
}

const PAGE = 100;

type Filter = "all" | "never" | "idle";

const FILTERS: { key: Filter; label: string; test: (s: AdminSite) => boolean }[] = [
  { key: "all", label: "All", test: () => true },
  { key: "never", label: "Never crawled", test: (s) => !s.lastCrawledAt },
  { key: "idle", label: "No runs in 7 days", test: (s) => s.recentRuns === 0 },
];

export default function AdminSitesPage() {
  const [offset, setOffset] = useState(0);
  const [filter, setFilter] = useState<Filter>("all");
  const sites = useOffsetPage<AdminSite>(`/api/v1/admin/sites?limit=${PAGE}&offset=${offset}`);
  const rows = sites.page?.data ?? [];
  const test = FILTERS.find((f) => f.key === filter)?.test ?? (() => true);
  const shown = rows.filter(test);
  const runs = rows.reduce((n, s) => n + s.recentRuns, 0);

  return (
    <AdminPage
      title="Sites"
      subtitle="See every website, the desks its owner turned on and how often its agents run."
      actions={
        <div className="flex flex-wrap gap-2">
          {FILTERS.map((f) => (
            <Pill key={f.key} active={filter === f.key} onClick={() => setFilter(f.key)}>
              {f.label} · {rows.filter(f.test).length}
            </Pill>
          ))}
        </div>
      }
    >
      <StatRow>
        <Stat label="Sites" value={sites.page?.pagination.total ?? "—"} />
        <Stat
          label="Agent runs per site, 7 days"
          value={rows.length ? Math.round(runs / rows.length) : "—"}
        />
        <Stat label="Never crawled" value={rows.filter((s) => !s.lastCrawledAt).length} />
        <Stat label="No desk on" value={rows.filter((s) => s.desks.length === 0).length} />
      </StatRow>
      <section className="rounded-2xl border border-edge bg-panel p-1.5">
        {sites.error && <p className="p-3 text-sm text-bad">{sites.error}</p>}
        {!sites.page ? (
          <Spinner className="py-10" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse">
              <thead>
                <tr className="border-b border-edge">
                  <th className={TH}>Site</th>
                  <th className={TH}>Owner</th>
                  <th className={TH}>Last crawl</th>
                  <th className={TH}>Desks on</th>
                  <th className={cn(TH, "text-right")}>Runs 7d</th>
                  <th className={TH}>Last agent run</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((s) => (
                  <tr key={s.id} className="border-b border-panel2">
                    <td className={TD}>
                      <div className="font-semibold text-ink">{s.domain}</div>
                      <div className="text-xs text-faint">{s.name}</div>
                    </td>
                    <td className={cn(TD, "text-sub")}>{s.ownerEmail}</td>
                    <td className={cn(TD, "whitespace-nowrap text-sub")}>
                      {s.lastCrawledAt ? when(s.lastCrawledAt) : "never"}
                    </td>
                    <td className={cn(TD, "text-[13px] text-sub")}>
                      {s.desks.length ? s.desks.map((d) => DESK_LABEL[d as DeskId] ?? d).join(" · ") : "—"}
                    </td>
                    <td className={cn(TD, "text-right tabular-nums")}>{s.recentRuns}</td>
                    <td className={cn(TD, "whitespace-nowrap text-sub")}>{when(s.lastRunAt)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {shown.length === 0 && <p className="py-8 text-center text-sm text-sub">No sites here.</p>}
          </div>
        )}
        <Pager pagination={sites.page?.pagination} onOffset={setOffset} />
      </section>
    </AdminPage>
  );
}
