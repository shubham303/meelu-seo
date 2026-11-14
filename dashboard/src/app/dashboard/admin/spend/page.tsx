"use client";

import { useState } from "react";
import { Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import { AdminPage, Pill, Stat, StatRow, TD, TH, money } from "../admin-shared";

interface VendorSpend {
  domain: string;
  capability: string;
  provider: string;
  calls: number;
  cacheHits: number;
  vendorCostMicros: number;
  chargedMicros: number;
}

interface ModelSpend {
  model: string;
  entries: number;
  chargedMicros: number;
}

interface SiteSpend {
  siteId: string;
  domain: string;
  vendorMicros: number;
  modelMicros: number;
}

interface Spend {
  days: number;
  vendorMicros: number;
  modelMicros: number;
  vendors: VendorSpend[];
  models: ModelSpend[];
  sites: SiteSpend[];
}

const PERIODS = [7, 30, 90];

function readable(text: string): string {
  return text.replace(/[_-]/g, " ").replace(/^\w/, (c) => c.toUpperCase());
}

export default function AdminSpendPage() {
  const [days, setDays] = useState(30);
  const { data, error } = useApi<Spend>(`/api/v1/admin/spend?days=${days}`);
  const calls = data?.vendors.reduce((n, v) => n + v.calls, 0) ?? 0;
  const hits = data?.vendors.reduce((n, v) => n + v.cacheHits, 0) ?? 0;
  const vendorCost = data?.vendors.reduce((n, v) => n + v.vendorCostMicros, 0) ?? 0;

  return (
    <AdminPage
      title="Vendor spend"
      subtitle="What Meelu pays each vendor, what the cache saves, and which sites drive the cost."
      actions={
        <div className="flex gap-2">
          {PERIODS.map((p) => (
            <Pill key={p} active={days === p} onClick={() => setDays(p)}>
              {p} days
            </Pill>
          ))}
        </div>
      }
    >
      {error && <p className="text-sm text-bad">{error}</p>}
      {!data ? (
        <Spinner />
      ) : (
        <>
          <StatRow>
            <Stat
              label="Model (Meelu-paid)"
              value={money(data.modelMicros)}
              hint="through the AI gateway; own-key use is not included"
            />
            <Stat label="Vendors, charged" value={money(data.vendorMicros)} hint={`vendor price ${money(vendorCost)}`} />
            <Stat label="Vendor calls" value={calls.toLocaleString("en-US")} />
            <Stat
              label="Served from cache"
              value={calls ? `${Math.round((hits / calls) * 100)}%` : "—"}
              hint={`${hits.toLocaleString("en-US")} calls cost nothing`}
            />
          </StatRow>

          <div className="flex flex-wrap items-start gap-[18px]">
            <section className="min-w-0 flex-[3_1_560px] rounded-2xl border border-edge bg-panel p-5">
              <h2 className="mb-2 font-display text-lg font-bold text-ink">By capability</h2>
              {data.vendors.length === 0 ? (
                <p className="py-6 text-sm text-sub">No vendor calls in this period.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse">
                    <thead>
                      <tr className="border-b border-edge">
                        <th className={TH}>Capability</th>
                        <th className={TH}>Vendor</th>
                        <th className={cn(TH, "text-right")}>Calls</th>
                        <th className={cn(TH, "text-right")}>From cache</th>
                        <th className={cn(TH, "text-right")}>Vendor price</th>
                        <th className={cn(TH, "text-right")}>Charged</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.vendors.map((v) => {
                        const cached = v.calls ? Math.round((v.cacheHits / v.calls) * 100) : 0;
                        return (
                          <tr key={`${v.domain}/${v.capability}/${v.provider}`} className="border-b border-panel2">
                            <td className={TD}>
                              <div className="font-semibold text-ink">{readable(v.capability)}</div>
                              <div className="text-xs text-faint">{readable(v.domain)}</div>
                            </td>
                            <td className={cn(TD, "text-sub")}>{v.provider}</td>
                            <td className={cn(TD, "text-right tabular-nums")}>{v.calls.toLocaleString("en-US")}</td>
                            <td
                              className={cn(
                                TD,
                                "text-right font-semibold tabular-nums",
                                cached >= 40 ? "text-good" : cached > 0 ? "text-warn" : "text-faint",
                              )}
                            >
                              {cached}%
                            </td>
                            <td className={cn(TD, "text-right tabular-nums")}>{money(v.vendorCostMicros)}</td>
                            <td className={cn(TD, "text-right tabular-nums")}>{money(v.chargedMicros)}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <div className="flex min-w-0 flex-[2_1_380px] flex-col gap-[18px]">
              <section className="rounded-2xl border border-edge bg-panel p-5">
                <h2 className="mb-2.5 font-display text-lg font-bold text-ink">Models</h2>
                {data.models.length === 0 ? (
                  <p className="text-sm text-sub">No Meelu-paid model use in this period.</p>
                ) : (
                  data.models.map((m) => (
                    <div key={m.model} className="flex justify-between gap-3 border-t border-panel2 py-1.5 text-[13px]">
                      <span className="min-w-0 truncate font-semibold text-ink">{m.model}</span>
                      <span className="shrink-0 text-sub">
                        {money(m.chargedMicros)} · {m.entries.toLocaleString("en-US")} calls
                      </span>
                    </div>
                  ))
                )}
              </section>
              <section className="rounded-2xl border border-edge bg-panel p-5">
                <h2 className="mb-2.5 font-display text-lg font-bold text-ink">Top sites by cost</h2>
                {data.sites.length === 0 ? (
                  <p className="text-sm text-sub">No site spent anything in this period.</p>
                ) : (
                  data.sites.slice(0, 15).map((s) => (
                    <div key={s.siteId} className="flex justify-between gap-3 border-t border-panel2 py-1.5 text-[13px]">
                      <span className="min-w-0 truncate font-semibold text-ink">{s.domain}</span>
                      <span className="shrink-0 text-sub">
                        {money(s.vendorMicros + s.modelMicros)} · model {money(s.modelMicros)} · vendors{" "}
                        {money(s.vendorMicros)}
                      </span>
                    </div>
                  ))
                )}
              </section>
            </div>
          </div>
        </>
      )}
    </AdminPage>
  );
}
