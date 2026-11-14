"use client";

import { useState } from "react";
import { Card, Select, Spinner } from "@/components/ui";
import { Sparkline } from "@/components/charts";
import { useApi, usePagedApi } from "@/lib/use-api";
import { BASE, count } from "./lib";
import type { LocalLocation, MetricsDay, SearchTerm } from "./types";

const RANGES = { 30: "Last 30 days", 90: "Last 90 days", 365: "Last 12 months" } as const;

function isoDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

const METRICS: Array<{ label: string; pick: (d: MetricsDay) => number }> = [
  {
    label: "Profile views",
    pick: (d) =>
      (d.impressionsDesktopMaps ?? 0) + (d.impressionsDesktopSearch ?? 0) + (d.impressionsMobileMaps ?? 0) + (d.impressionsMobileSearch ?? 0),
  },
  { label: "Calls", pick: (d) => d.calls ?? 0 },
  { label: "Directions", pick: (d) => d.directions ?? 0 },
  { label: "Website clicks", pick: (d) => d.websiteClicks ?? 0 },
];

export function PerformanceTab({ location }: { location: LocalLocation }) {
  const [days, setDays] = useState<keyof typeof RANGES>(90);
  const metrics = useApi<MetricsDay[]>(`${BASE}/locations/${location.id}/metrics?start=${isoDaysAgo(days)}&end=${isoDaysAgo(1)}`);
  const terms = usePagedApi<SearchTerm>(`${BASE}/locations/${location.id}/search-terms?page=1&page_size=50`);
  const rows = metrics.data ?? [];
  const termRows = terms.data?.data ?? [];
  const month = termRows[0]?.month;
  const views = rows.map(METRICS[0].pick).reduce((a, b) => a + b, 0);
  const maps = rows.reduce((a, d) => a + (d.impressionsDesktopMaps ?? 0) + (d.impressionsMobileMaps ?? 0), 0);

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Select className="w-44" aria-label="Range" value={days} onChange={(e) => setDays(Number(e.target.value) as keyof typeof RANGES)}>
          {Object.entries(RANGES).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </Select>
        <span className="text-xs text-faint">Google reports these numbers a few days late.</span>
      </div>
      {metrics.loading && !metrics.data ? (
        <Spinner className="py-10" />
      ) : rows.length === 0 ? (
        <Card className="p-8 text-center text-sm text-sub">No performance numbers yet. They arrive with the first sync.</Card>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {METRICS.map((m) => {
              const series = rows.map(m.pick);
              return (
                <Card key={m.label} className="p-4">
                  <p className="text-xs uppercase tracking-wide text-sub">{m.label}</p>
                  <p className="mt-1.5 font-display text-2xl text-ink">{count(series.reduce((a, b) => a + b, 0))}</p>
                  <div className="mt-2">
                    <Sparkline data={series} width={200} height={36} stroke="var(--color-accent)" />
                  </div>
                </Card>
              );
            })}
          </div>
          {views > 0 && (
            <p className="text-xs text-sub">
              {Math.round((maps / views) * 100)}% of profile views came from Google Maps, the rest from Google Search.
            </p>
          )}
        </>
      )}
      <Card className="p-4">
        <h3 className="font-display text-lg text-ink">What people searched to find you</h3>
        <p className="mb-3 text-xs text-faint">
          {month ? `Searches the profile showed for in ${new Date(month).toLocaleDateString(undefined, { month: "long", year: "numeric" })}.` : ""} Google hides exact counts under 15.
        </p>
        {terms.loading && !terms.data ? (
          <Spinner className="py-6" />
        ) : termRows.length === 0 ? (
          <p className="text-sm text-sub">No search terms yet.</p>
        ) : (
          <table className="w-full text-sm">
            <tbody>
              {termRows
                .filter((t) => t.month === month)
                .map((t) => (
                  <tr key={t.term} className="border-t border-edge">
                    <td className="py-1.5 text-ink">{t.term}</td>
                    <td className="py-1.5 text-right tabular-nums text-sub">
                      {t.impressions != null ? count(t.impressions) : `< ${t.belowThreshold ?? 15}`}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        )}
      </Card>
    </section>
  );
}
