"use client";

import { useMemo, useState, type ReactNode } from "react";
import { CheckCheck } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Button, Card, Spinner } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import type { LocalLocation, LocalMetricDay, LocalProfileChange, LocalSearchTerm } from "@/lib/types";
import { cn, formatDate, formatRelative } from "@/lib/utils";
import { LineChart, type ChartSeries } from "../../seo/search/line-chart";
import { useLocalDesk, useRefreshOnSync } from "../local-context";
import { formatChangeValue, formatHoursEntry, formatSpecialHours, labelOf } from "../lib";
import { Pager } from "../widgets";

const PAGE_SIZE = 10;

const METRIC_SERIES: Array<{ key: "calls" | "directions" | "websiteClicks"; name: string; color: string }> = [
  { key: "calls", name: "Calls", color: "#2563eb" },
  { key: "directions", name: "Directions", color: "#1baf7a" },
  { key: "websiteClicks", name: "Website clicks", color: "#d97706" },
];

export default function LocalProfilePage() {
  const { location } = useLocalDesk();
  if (!location) return null;
  return (
    <PageEnter>
      <div className="space-y-5">
        <ProfileFields location={location} />
        <MetricsCard locationId={location.id} />
        <ChangesCard locationId={location.id} />
        <SearchTermsCard locationId={location.id} />
      </div>
    </PageEnter>
  );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid gap-1 border-b border-edge py-2.5 last:border-0 sm:grid-cols-[180px_1fr]">
      <dt className="text-xs font-medium text-sub">{label}</dt>
      <dd className="text-sm text-ink">{children}</dd>
    </div>
  );
}

function Missing() {
  return <span className="text-faint">Not set</span>;
}

function List({ items, format }: { items: unknown[]; format: (v: unknown) => string }) {
  if (items.length === 0) return <Missing />;
  return (
    <ul className="space-y-0.5">
      {items.map((v, i) => (
        <li key={i}>{format(v)}</li>
      ))}
    </ul>
  );
}

function profileStatus(state: Record<string, unknown>): ReactNode {
  const entries = Object.entries(state);
  if (entries.length === 0) return <Missing />;
  return (
    <span className="flex flex-wrap gap-1.5">
      {entries.map(([k, v]) => {
        const bad = (k === "verified" && v === false) || (k !== "verified" && v === true);
        return (
          <Badge key={k} tone={bad ? "bad" : "neutral"}>
            {k}: {typeof v === "boolean" ? (v ? "yes" : "no") : labelOf(v)}
          </Badge>
        );
      })}
    </span>
  );
}

function ProfileFields({ location }: { location: LocalLocation }) {
  return (
    <Card>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-display text-lg text-ink">{location.title}</h2>
        <span className="text-xs text-faint">
          {location.syncedAt ? `Synced ${formatRelative(location.syncedAt)}` : "Not synced yet"}
        </span>
      </div>
      <p className="mb-3 text-xs text-sub">
        What Google shows today. Meelu never edits the profile. Make changes in your Business Profile.
      </p>
      <dl>
        <Row label="Primary category">{location.primaryCategory ?? <Missing />}</Row>
        <Row label="Other categories">
          {location.additionalCategories.length ? location.additionalCategories.join(", ") : <Missing />}
        </Row>
        {location.isServiceArea ? (
          <Row label="Service area">
            <List items={location.serviceArea} format={labelOf} />
          </Row>
        ) : (
          <Row label="Address">{location.address ?? <Missing />}</Row>
        )}
        <Row label="Phone">{location.phone ?? <Missing />}</Row>
        <Row label="Website">
          {location.websiteUri ? (
            <a href={location.websiteUri} target="_blank" rel="noreferrer" className="text-accent hover:underline">
              {location.websiteUri}
            </a>
          ) : (
            <Missing />
          )}
        </Row>
        <Row label="Hours">
          <List items={location.hours} format={formatHoursEntry} />
        </Row>
        <Row label="Special hours">
          <List items={location.specialHours} format={formatSpecialHours} />
        </Row>
        <Row label="Services">
          <List items={location.services} format={labelOf} />
        </Row>
        <Row label="Description">
          {location.description ? <span className="whitespace-pre-line">{location.description}</span> : <Missing />}
        </Row>
        <Row label="Profile status">{profileStatus(location.profileState)}</Row>
      </dl>
    </Card>
  );
}

function MetricsCard({ locationId }: { locationId: string }) {
  const metrics = useApi<LocalMetricDay[]>(`/api/v1/local/locations/${locationId}/metrics?days=90`);
  useRefreshOnSync(metrics.refresh);
  const days = useMemo(() => metrics.data ?? [], [metrics.data]);
  const series: ChartSeries[] = useMemo(
    () => METRIC_SERIES.map((m) => ({ name: m.name, color: m.color, values: days.map((d) => d[m.key]) })),
    [days],
  );
  const totals = METRIC_SERIES.map((m) => ({ ...m, total: days.reduce((sum, d) => sum + d[m.key], 0) }));

  return (
    <Card>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-3">
        <h2 className="font-display text-lg text-ink">Calls, directions and website clicks</h2>
        <span className="text-xs text-faint">per day · last 90 days</span>
      </div>
      {metrics.loading && !metrics.data ? (
        <Spinner />
      ) : days.length === 0 ? (
        <p className="py-8 text-center text-sm text-sub">No profile metrics yet. They arrive with the next sync.</p>
      ) : (
        <>
          <div className="mb-2 flex flex-wrap gap-4 text-xs text-sub">
            {totals.map((t) => (
              <span key={t.key} className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-sm" style={{ background: t.color }} />
                {t.name} <span className="tabular-nums text-ink">{t.total.toLocaleString()}</span>
              </span>
            ))}
          </div>
          <LineChart labels={days.map((d) => d.day)} series={series} format={(v) => String(Math.round(v))} />
        </>
      )}
    </Card>
  );
}

function ChangesCard({ locationId }: { locationId: string }) {
  const [page, setPage] = useState(1);
  const changes = usePagedApi<LocalProfileChange>(
    `/api/v1/local/locations/${locationId}/changes?page=${page}&page_size=${PAGE_SIZE}`,
  );
  const { refreshLocations, announceChange } = useLocalDesk();
  useRefreshOnSync(changes.refresh);
  const [marking, setMarking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const rows = changes.data?.data ?? [];
  const pagination = changes.data?.pagination;

  const markSeen = async () => {
    setMarking(true);
    setError(null);
    try {
      await api(`/api/v1/local/locations/${locationId}/changes/seen`, { method: "POST", body: {} });
      await Promise.all([changes.refresh(), refreshLocations()]);
      announceChange();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Marking did not save.");
    } finally {
      setMarking(false);
    }
  };

  return (
    <section id="changes" className="scroll-mt-6">
      <Card className="p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-3.5">
          <div>
            <h2 className="font-display text-lg text-ink">Changes</h2>
            <p className="text-xs text-faint">Found by comparing each sync with the one before. Google&apos;s own edits are marked.</p>
          </div>
          <Button size="sm" variant="outline" disabled={marking || rows.length === 0} onClick={() => void markSeen()}>
            <CheckCheck size={13} /> Mark all seen
          </Button>
        </div>
        {error && <p className="px-4 pt-3 text-sm text-bad">{error}</p>}
        {changes.loading && !changes.data ? (
          <Spinner className="py-8" />
        ) : rows.length === 0 ? (
          <p className="px-4 py-5 text-sm text-sub">No changes since the first sync.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-sm">
              <thead>
                <tr className="text-left text-xs text-sub">
                  <th className="border-b border-edge px-4 py-2.5 font-medium">Field</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">Before</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">After</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">Made by</th>
                  <th className="border-b border-edge px-4 py-2.5 font-medium">Found</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((c) => {
                  const google = c.madeBy === "google";
                  return (
                    <tr key={c.id} className={cn(google && "bg-warn/5")}>
                      <td className="border-b border-edge px-4 py-2.5 font-medium text-ink">
                        <span className="flex items-center gap-2">
                          {c.field.replace(/_/g, " ")}
                          {!c.seenAt && <span className="h-1.5 w-1.5 rounded-full bg-accent" aria-label="Not seen" />}
                        </span>
                      </td>
                      <td className="max-w-[240px] border-b border-edge px-2 py-2.5 text-sub">
                        <span className="line-clamp-3">{formatChangeValue(c.before)}</span>
                      </td>
                      <td className="max-w-[240px] border-b border-edge px-2 py-2.5 text-ink">
                        <span className="line-clamp-3">{formatChangeValue(c.after)}</span>
                      </td>
                      <td className="border-b border-edge px-2 py-2.5">
                        {google ? <Badge tone="warn">Google</Badge> : <Badge>You</Badge>}
                      </td>
                      <td className="whitespace-nowrap border-b border-edge px-4 py-2.5 text-sub">
                        {formatRelative(c.detectedAt)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        {pagination && (
          <Pager page={pagination.page} pageSize={pagination.page_size} total={pagination.total} onPage={setPage} />
        )}
      </Card>
    </section>
  );
}

function monthLabel(month: string): string {
  return new Date(month.slice(0, 10) + "T00:00:00Z").toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

function SearchTermsCard({ locationId }: { locationId: string }) {
  const [page, setPage] = useState(1);
  const terms = usePagedApi<LocalSearchTerm>(
    `/api/v1/local/locations/${locationId}/search-terms?page=${page}&page_size=${PAGE_SIZE}`,
  );
  useRefreshOnSync(terms.refresh);
  const rows = terms.data?.data ?? [];
  const pagination = terms.data?.pagination;

  return (
    <Card className="p-0">
      <div className="border-b border-edge px-4 py-3.5">
        <h2 className="font-display text-lg text-ink">What people searched to find you</h2>
        <p className="text-xs text-faint">
          Monthly, from Google. Google shows small counts only as a range, so they read as &quot;under N&quot;.
        </p>
      </div>
      {terms.loading && !terms.data ? (
        <Spinner className="py-8" />
      ) : rows.length === 0 ? (
        <p className="px-4 py-5 text-sm text-sub">No search terms yet. They arrive with the next sync.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[480px] text-sm">
            <thead>
              <tr className="text-left text-xs text-sub">
                <th className="border-b border-edge px-4 py-2.5 font-medium">Search</th>
                <th className="border-b border-edge px-2 py-2.5 font-medium">Month</th>
                <th className="border-b border-edge px-4 py-2.5 text-right font-medium">Impressions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((t) => (
                <tr key={t.id}>
                  <td className="border-b border-edge px-4 py-2.5 text-ink">{t.term}</td>
                  <td className="whitespace-nowrap border-b border-edge px-2 py-2.5 text-sub" title={formatDate(t.month)}>
                    {monthLabel(t.month)}
                  </td>
                  <td className="border-b border-edge px-4 py-2.5 text-right tabular-nums">
                    {t.impressions != null
                      ? t.impressions.toLocaleString()
                      : t.belowThreshold != null
                        ? `under ${t.belowThreshold}`
                        : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pagination && (
        <Pager page={pagination.page} pageSize={pagination.page_size} total={pagination.total} onPage={setPage} />
      )}
    </Card>
  );
}
