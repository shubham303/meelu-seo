"use client";

import { useCallback, useMemo, useState } from "react";
import Link from "next/link";
import { BarChart3 } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Chip, MeeluAvatar, Page, useAskMeelu } from "@/components/page";
import { EmptyState, Spinner } from "@/components/ui";
import {
  ChartLegend,
  LineChart,
  MAX_HISTORY_DAYS,
  MetricTile,
  PeriodPicker,
  periodOf,
  type ChartSeries,
} from "@/components/metric-chart";
import { PAGE_CHANGE_COLOR, usePageChangeMarkers } from "@/components/page-changes";
import { CONNECTIONS_HREF } from "@/components/desks";
import {
  INSIGHT_KIND_COLOR,
  INSIGHT_KIND_LABEL,
  INSIGHT_KIND_STYLE,
  discussInsightMessage,
  useInsights,
} from "@/components/insights";
import { plainChips } from "@/features/prompt-chips/lib";
import {
  PickerShell,
  PropertyOption,
  SyncProgress,
  SyncStatus,
  useGoogleSources,
  useSyncJobs,
} from "@/features/google-sync/google-sync";
import { api, useApi } from "@/lib/use-api";
import { cn, formatDate, formatRelative } from "@/lib/utils";
import type { SiteProfile } from "@/lib/types";
import { countryName } from "../search/shared";

interface Totals {
  users: number;
  newUsers: number;
  sessions: number;
  engagedSessions: number;
  pageViews: number;
  engagementSeconds: number;
  keyEvents: number;
  revenue: number;
}

interface RollupRow {
  key: string[];
  sessions: number;
  prevSessions: number;
  users: number;
  engagedSessions: number;
  keyEvents: number;
  revenue: number;
}

interface Overview {
  connected: boolean;
  property: string | null;
  hasData: boolean;
  days: number;
  firstDay: string | null;
  lastDay: string | null;
  totals: { current: Totals; previous: Totals };
  channels: RollupRow[];
  active?: { id: string } | null;
}

interface SeriesPoint {
  day: string;
  users: number;
  sessions: number;
  engagedSessions: number;
  keyEvents: number;
  revenue: number;
  organicSessions: number;
}

interface LandingRow {
  landingPage: string;
  title: string | null;
  sessions: number;
  prevSessions: number;
  engagedSessions: number;
  keyEvents: number;
  revenue: number;
}

type MetricKey = "sessions" | "users" | "engagedSessions" | "keyEvents" | "revenue";

const ORGANIC = "Organic Search";

const METRICS: Record<MetricKey, { label: string; color: string }> = {
  sessions: { label: "Visits", color: "#4f46e5" },
  users: { label: "Visitors", color: "#f59e0b" },
  engagedSessions: { label: "Engaged visits", color: "#10b981" },
  keyEvents: { label: "Key actions", color: "#ef4444" },
  revenue: { label: "Revenue", color: "#8b5cf6" },
};

const CHANNEL_COLORS = ["#4f46e5", "#f59e0b", "#10b981", "#0ea5e9", "#ec4899", "#8b5cf6", "#94a3b8"];

const ASK_CHIPS = plainChips([
  "Why did my visits change this month?",
  "Which channel brings visitors who sign up?",
  "Which landing pages lose the most visitors?",
]);

function short(v: number): string {
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1).replace(".0", "")}M`;
  if (v >= 1000) return `${(v / 1000).toFixed(1).replace(".0", "")}k`;
  return Math.round(v).toLocaleString("en-US");
}

function rate(part: number, whole: number, digits = 0): string {
  return whole > 0 ? `${((part / whole) * 100).toFixed(digits)}%` : "—";
}

function change(cur: number, prev: number): { text: string; good: boolean } | null {
  if (prev <= 0) return null;
  const p = Math.round(((cur - prev) / prev) * 100);
  return { text: `${p >= 0 ? "↑" : "↓"} ${Math.abs(p)}%`, good: p >= 0 };
}

export default function TrafficPage() {
  const [range, setRange] = useState(28);
  const period = periodOf(range);
  const { data: overview, error, refresh } = useApi<Overview>(`/api/v1/site/traffic?days=${range}`);
  const { data: site } = useApi<SiteProfile>("/api/v1/site");
  const google = useGoogleSources();
  const ga = google.find("analytics");
  const refreshGoogle = google.refresh;
  const refreshAll = useCallback(() => {
    void refresh();
    void refreshGoogle();
  }, [refresh, refreshGoogle]);
  const sync = useSyncJobs("/api/v1/site/traffic", refreshAll);
  const [changingProperty, setChangingProperty] = useState(false);
  const connected = ga?.connected === true;
  const hasProperty = !!ga?.property;
  const showPicker = connected && !sync.active && (!hasProperty || changingProperty);
  const [channel, setChannel] = useState<string | null>(null);

  return (
    <PageEnter>
      <Page
        title="Traffic"
        subtitle={`See who visits ${site?.domain ?? "your site"}, where they come from, what they do there and what changed, using data from Google Analytics.`}
        askAction="ask-analytics"
        askTitle="Ask Meelu — Traffic"
        askChips={ASK_CHIPS}
        askHint="Ask about your visitors, where they come from, or what changed."
        wide
      >
        {overview?.property && (
          <p className="-mt-4 text-[13px] text-faint">
            Property <b className="text-[#334155]">{overview.property}</b>
            {overview.firstDay && ` · history since ${formatDate(overview.firstDay)}`}
            {overview.lastDay && ` · data through ${formatDate(overview.lastDay)}`}
            {connected && !changingProperty && (
              <>
                {" · "}
                <button type="button" onClick={() => setChangingProperty(true)} className="text-accent-hi hover:underline cursor-pointer">
                  Change
                </button>
              </>
            )}
          </p>
        )}

        <SyncProgress sync={sync} noun="traffic data" />
        <SyncStatus sync={sync} />
        {showPicker && (
          <TrafficPropertyPicker
            current={ga?.property ?? null}
            onCancel={hasProperty ? () => setChangingProperty(false) : undefined}
            onPicked={async () => {
              setChangingProperty(false);
              refreshAll();
              await sync.start();
            }}
          />
        )}

        {!overview && !error && <Spinner />}
        {!overview && error && <p className="text-sm text-bad">{error}</p>}

        {overview && !overview.hasData && (
          <EmptyState
            icon={BarChart3}
            title={connected && hasProperty ? "Your traffic data is on its way" : "Connect Google Analytics to see this page"}
            hint={
              connected && hasProperty
                ? "The first sync brings in 16 months of visits, channels, pages and key actions, and after that Meelu updates it every day."
                : connected
                  ? "Pick the Analytics property that measures this site above, and Meelu will bring in 16 months of data."
                  : "Google Analytics counts the people who visit your site. Connect it in Settings and Meelu will bring in 16 months of data."
            }
            action={
              connected ? undefined : (
                <Link
                  href={CONNECTIONS_HREF}
                  className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi"
                >
                  Connect Google Analytics
                </Link>
              )
            }
          />
        )}

        {overview?.hasData && (
          <>
            <ChartCard range={range} onRange={setRange} overview={overview} channel={channel} />
            <WhatChanged />
            <Channels
              rows={overview.channels}
              total={overview.totals.current.sessions}
              phrase={period.phrase}
              channel={channel}
              onChannel={(c) => setChannel(channel === c ? null : c)}
            />
            <div className="flex flex-wrap items-start gap-5">
              <LandingPages range={range} channel={channel} />
              {overview.totals.current.keyEvents > 0 && (
                <Funnel range={range} phrase={period.phrase} visits={overview.totals.current.sessions} />
              )}
            </div>
            <div className="grid grid-cols-[repeat(auto-fit,minmax(280px,1fr))] gap-5">
              <Devices range={range} />
              <Countries range={range} />
              <NewAndReturning totals={overview.totals.current} />
            </div>
          </>
        )}
      </Page>
    </PageEnter>
  );
}

function ChartCard({
  range,
  onRange,
  overview,
  channel,
}: {
  range: number;
  onRange: (d: number) => void;
  overview: Overview;
  channel: string | null;
}) {
  const [metric, setMetric] = useState<MetricKey>("sessions");
  const { data: series } = useApi<{ points: SeriesPoint[] }>(`/api/v1/site/traffic/series?days=${range}`);
  const withPrevious = range * 2 <= MAX_HISTORY_DAYS;
  const { data: doubled } = useApi<{ points: SeriesPoint[] }>(
    withPrevious ? `/api/v1/site/traffic/series?days=${range * 2}` : null,
  );
  const cur = overview.totals.current;
  const prev = overview.totals.previous;
  const showRevenue = cur.revenue > 0 || prev.revenue > 0;
  const keys = (Object.keys(METRICS) as MetricKey[]).filter((k) => k !== "revenue" || showRevenue);
  const active = keys.includes(metric) ? metric : "sessions";
  const organicOnly = channel === ORGANIC && active === "sessions";
  const pick = (p: SeriesPoint) => (organicOnly ? p.organicSessions : p[active]);
  const mt = METRICS[active];
  const fmt = active === "revenue" ? (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: 0 }) : short;

  const points = useMemo(() => series?.points ?? [], [series]);
  const labels = useMemo(() => points.map((p) => p.day), [points]);
  const { markers, days } = usePageChangeMarkers(labels);

  const chartSeries: ChartSeries[] = [];
  if (points.length) {
    chartSeries.push({ name: organicOnly ? "Google search, this period" : "This period", color: mt.color, values: points.map(pick) });
    const before = doubled?.points ?? [];
    if (before.length >= range * 2) {
      chartSeries.push({
        name: "Previous period",
        color: "#94a3b8",
        dashed: true,
        values: before.slice(0, range).map(pick),
      });
    }
  }

  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-3.5 flex flex-col-reverse gap-3">
        <div role="group" aria-label="Chart metric" className="grid grid-cols-[repeat(auto-fit,minmax(150px,1fr))] gap-2.5">
          {keys.map((key) => {
            const d = change(cur[key], prev[key]);
            return (
              <MetricTile
                key={key}
                label={METRICS[key].label}
                color={METRICS[key].color}
                value={key === "revenue" ? cur.revenue.toLocaleString("en-US", { maximumFractionDigits: 0 }) : short(cur[key])}
                delta={d ? `${d.text} vs previous` : null}
                good={d ? d.good : null}
                active={active === key}
                onClick={() => setMetric(key)}
              />
            );
          })}
        </div>
        <div className="self-end">
          <PeriodPicker value={range} onChange={onRange} />
        </div>
      </div>
      <div className="mb-1.5 flex flex-wrap justify-between gap-3 text-[13px] text-sub">
        <span>
          <b className="text-ink">{mt.label}</b> per day
          {organicOnly
            ? " · from Google search only"
            : channel
              ? ` · the chart shows every channel, but the landing pages below show ${channel} only`
              : ""}
        </span>
        <ChartLegend items={chartSeries.map((s) => ({ label: s.name, color: s.color, dashed: s.dashed }))} />
      </div>
      {!series ? (
        <Spinner />
      ) : chartSeries.length === 0 ? (
        <p className="py-8 text-center text-sm text-sub">No data in this window.</p>
      ) : (
        <LineChart labels={labels} series={chartSeries} format={fmt} markers={markers} />
      )}
      {days.length > 0 && (
        <div className="mt-2.5">
          <span className="text-xs font-bold text-faint">Changes Meelu saw on your pages:</span>
          <div className="mt-1 flex flex-col gap-1 text-[13px] text-[#334155]">
            {days.slice(-6).map((d) => (
              <span key={d.day} className="flex items-baseline gap-2">
                <span className="w-3 shrink-0 -translate-y-[3px]" style={{ borderTop: `2px dashed ${PAGE_CHANGE_COLOR}` }} />
                <b className="min-w-12">{formatDate(d.day).replace(/, \d{4}$/, "")}</b>
                {d.text}
              </span>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

function WhatChanged() {
  const ask = useAskMeelu();
  const { data } = useInsights();
  const list = (data?.data ?? []).filter((i) => i.area === "traffic" || i.area === "signups").slice(0, 4);
  const [picked, setPicked] = useState<string | null>(null);
  const current = list.find((i) => i.id === picked) ?? list[0] ?? null;

  return (
    <section aria-label="What changed and why">
      <div className="mb-3 flex flex-wrap items-center gap-2.5">
        <MeeluAvatar size={24} />
        <h2 className="font-display text-lg font-bold text-ink">What changed and why</h2>
        {list[0] && (
          <span className="text-[13px] text-faint">
            latest {formatRelative(list[0].createdAt)} · {list.length} finding{list.length === 1 ? "" : "s"}
          </span>
        )}
        <Link href="/dashboard/insights" className="ml-auto text-[13px] font-semibold">
          All insights →
        </Link>
      </div>
      {list.length === 0 ? (
        <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">
          There are no findings about your traffic yet. Turn on the Analytics desk and its agents will check your
          visits every few days, then explain here what changed.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-3">
            {list.map((i) => (
              <button
                key={i.id}
                type="button"
                onClick={() => setPicked(i.id)}
                className={cn(
                  "rounded-2xl border bg-panel p-4 text-left transition-colors cursor-pointer",
                  current?.id === i.id ? "border-accent shadow-[0_0_0_3px_#eef2ff]" : "border-edge hover:border-edge2",
                )}
              >
                <div className="mb-2 flex justify-between gap-2">
                  <Chip className={INSIGHT_KIND_STYLE[i.kind]}>{INSIGHT_KIND_LABEL[i.kind]}</Chip>
                  {i.event && <span className="truncate text-xs text-faint">{i.event}</span>}
                </div>
                {i.facts[0] && (
                  <div className="font-display text-2xl font-bold" style={{ color: INSIGHT_KIND_COLOR[i.kind] }}>
                    {i.facts[0].value}
                  </div>
                )}
                <div className="mb-1 font-semibold text-ink">{i.title}</div>
                <div className="line-clamp-3 text-[13px] text-sub">{i.body}</div>
              </button>
            ))}
          </div>
          {current && (
            <div className="mt-3 flex flex-wrap items-center gap-3.5 rounded-2xl border border-[#c7d2fe] bg-accent-soft px-[18px] py-4">
              <div className="flex-[1_1_300px]">
                <div className="mb-0.5 font-bold text-ink">How Meelu worked this out</div>
                <div className="text-[13px] text-[#3730a3]">{current.how}</div>
              </div>
              <button
                type="button"
                onClick={() =>
                  ask({
                    askAction: "ask-analytics",
                    askTitle: current.title.length > 60 ? `${current.title.slice(0, 57)}…` : current.title,
                    taskKey: `insight:${current.id}`,
                    autoStart: discussInsightMessage(current),
                  })
                }
                className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 cursor-pointer"
              >
                Discuss with Meelu
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}

function Channels({
  rows,
  total,
  phrase,
  channel,
  onChannel,
}: {
  rows: RollupRow[];
  total: number;
  phrase: string;
  channel: string | null;
  onChannel: (c: string) => void;
}) {
  if (rows.length === 0) return null;
  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-3">
        <h2 className="font-display text-lg font-bold text-ink">Where visitors come from</h2>
        <span className="text-[13px] text-faint">{phrase} · click a channel to see only that channel</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[720px] border-collapse text-sm">
          <thead>
            <tr className="border-b border-edge text-left text-xs text-faint">
              <th className="px-3 py-2.5 font-semibold">Channel</th>
              <th className="px-3 py-2.5 text-right font-semibold">Visits</th>
              <th className="px-3 py-2.5 font-semibold">Change</th>
              <th className="px-3 py-2.5 text-right font-semibold">Engaged</th>
              <th className="px-3 py-2.5 text-right font-semibold">Key actions</th>
              <th className="px-3 py-2.5 text-right font-semibold">Action rate</th>
              <th className="w-[22%] px-3 py-2.5 font-semibold">Share of visits</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => {
              const name = r.key[0];
              const color = CHANNEL_COLORS[i % CHANNEL_COLORS.length];
              const d = change(r.sessions, r.prevSessions);
              return (
                <tr
                  key={name}
                  onClick={() => onChannel(name)}
                  aria-selected={channel === name}
                  className={cn(
                    "cursor-pointer border-b border-panel2 transition-colors",
                    channel === name ? "bg-accent-soft/60" : "hover:bg-panel2",
                  )}
                >
                  <td className="px-3 py-3 font-semibold text-ink">
                    <span className="inline-flex items-center gap-2">
                      <span className="h-2 w-2 rounded-full" style={{ background: color }} />
                      {name}
                    </span>
                  </td>
                  <td className="px-3 py-3 text-right tabular-nums">{short(r.sessions)}</td>
                  <td className="px-3 py-3">
                    <span className={cn("font-semibold", d === null ? "text-faint" : d.good ? "text-good" : "text-bad")}>
                      {d?.text ?? "new"}
                    </span>
                  </td>
                  <td className="px-3 py-3 text-right tabular-nums">{rate(r.engagedSessions, r.sessions)}</td>
                  <td className="px-3 py-3 text-right tabular-nums">{short(r.keyEvents)}</td>
                  <td className="px-3 py-3 text-right tabular-nums">{rate(r.keyEvents, r.sessions, 1)}</td>
                  <td className="px-3 py-3">
                    <div className="h-2 rounded bg-panel2">
                      <div className="h-full rounded" style={{ width: rate(r.sessions, total), background: color }} />
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

type LandingSort = "sessions" | "keyEvents" | "revenue" | "delta";

function LandingPages({ range, channel }: { range: number; channel: string | null }) {
  const [sort, setSort] = useState<LandingSort>("sessions");
  const [offset, setOffset] = useState(0);
  const [scope, setScope] = useState(`${range}|${channel}|${sort}`);
  if (scope !== `${range}|${channel}|${sort}`) {
    setScope(`${range}|${channel}|${sort}`);
    setOffset(0);
  }
  const { data } = useApi<{ pages: LandingRow[]; total: number }>(
    `/api/v1/site/traffic/pages?days=${range}&sort=${sort}&limit=10&offset=${offset}${channel ? `&channel=${encodeURIComponent(channel)}` : ""}`,
  );
  const head = (label: string, key: LandingSort | null) => (
    <th className="px-3 py-2.5 text-right font-semibold">
      {key ? (
        <button type="button" onClick={() => setSort(key)} className="cursor-pointer whitespace-nowrap hover:text-ink">
          {label}
          {sort === key ? " ↓" : ""}
        </button>
      ) : (
        label
      )}
    </th>
  );
  return (
    <section className="min-w-0 flex-[2_1_520px] rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-3">
        <h2 className="font-display text-lg font-bold text-ink">Pages people land on</h2>
        <span className="text-[13px] text-faint">The first page of each visit{channel ? ` · ${channel}` : ""}</span>
      </div>
      {!data ? (
        <Spinner />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] border-collapse text-sm">
            <thead>
              <tr className="border-b border-edge text-xs text-faint">
                <th className="px-3 py-2.5 text-left font-semibold">Page</th>
                {head("Visits", "sessions")}
                {head("Change", "delta")}
                {head("Engaged", null)}
                {head("Key actions", "keyEvents")}
                {head("Action rate", null)}
              </tr>
            </thead>
            <tbody>
              {data.pages.map((r) => {
                const d = change(r.sessions, r.prevSessions);
                return (
                  <tr key={r.landingPage} className="border-b border-panel2">
                    <td className="max-w-72 truncate px-3 py-2.5 font-semibold text-ink" title={r.title ?? r.landingPage}>
                      {r.landingPage}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{short(r.sessions)}</td>
                    <td className={cn("px-3 py-2.5 text-right font-semibold", d === null ? "text-faint" : d.good ? "text-good" : "text-bad")}>
                      {d?.text ?? "new"}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{rate(r.engagedSessions, r.sessions)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{short(r.keyEvents)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{rate(r.keyEvents, r.sessions, 1)}</td>
                  </tr>
                );
              })}
              {data.pages.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-3 py-6 text-center text-sub">
                    No landing pages in this window.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
      {data && data.total > 10 && (
        <div className="mt-2.5 flex items-center justify-between text-[13px] text-faint">
          <span>
            {offset + 1}–{offset + data.pages.length} of {data.total.toLocaleString()}
          </span>
          <span className="flex gap-1.5">
            <PagerButton disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 10))}>
              Previous
            </PagerButton>
            <PagerButton disabled={offset + data.pages.length >= data.total} onClick={() => setOffset(offset + 10)}>
              Next
            </PagerButton>
          </span>
        </div>
      )}
    </section>
  );
}

function PagerButton({ children, onClick, disabled }: { children: React.ReactNode; onClick: () => void; disabled: boolean }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="inline-flex min-h-8 items-center rounded-[10px] border border-edge2 bg-panel px-3 text-[13px] font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
    >
      {children}
    </button>
  );
}

function Funnel({ range, phrase, visits }: { range: number; phrase: string; visits: number }) {
  const { data } = useApi<{ rows: RollupRow[] }>(`/api/v1/site/traffic/breakdown?by=event&days=${range}&limit=50`);
  const steps = (data?.rows ?? [])
    .filter((r) => r.keyEvents > 0)
    .sort((a, b) => b.keyEvents - a.keyEvents)
    .slice(0, 4);
  if (data && steps.length === 0) return null;
  return (
    <section className="min-w-0 flex-[1_1_320px] rounded-2xl border border-edge bg-panel p-5">
      <h2 className="mb-1 font-display text-lg font-bold text-ink">From visit to key action</h2>
      <p className="mb-3.5 text-[13px] text-sub">These are the key events you set in Google Analytics, {phrase}.</p>
      {!data ? (
        <Spinner />
      ) : (
        <div className="flex flex-col gap-3">
          {[{ name: "Visits", n: visits }, ...steps.map((s) => ({ name: s.key[0], n: s.keyEvents }))].map((s, i) => (
            <div key={s.name}>
              <div className="mb-1 flex justify-between">
                <span className="font-semibold text-ink">{s.name}</span>
                <span className="text-sub">
                  {short(s.n)} {i > 0 && <span className="text-xs text-faint">{rate(s.n, visits, 1)} of visits</span>}
                </span>
              </div>
              <div className="h-2.5 rounded-[5px] bg-panel2">
                <div className="h-full rounded-[5px] bg-accent" style={{ width: `${Math.max(1, Math.min(100, visits ? (s.n / visits) * 100 : 0))}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

const DEVICE_COLORS = ["#4f46e5", "#f59e0b", "#94a3b8", "#10b981"];

function Devices({ range }: { range: number }) {
  const { data } = useApi<{ rows: RollupRow[] }>(`/api/v1/site/traffic/breakdown?by=device&days=${range}&limit=10`);
  const rows = data?.rows ?? [];
  const total = rows.reduce((n, r) => n + r.sessions, 0);
  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <h2 className="mb-3 font-display text-base font-bold text-ink">Devices</h2>
      {!data ? (
        <Spinner />
      ) : total === 0 ? (
        <p className="text-sub">No visits in this window.</p>
      ) : (
        <>
          <div className="mb-3 flex h-3.5 overflow-hidden rounded-[7px]">
            {rows.map((r, i) => (
              <div key={r.key[0]} style={{ width: rate(r.sessions, total, 1), background: DEVICE_COLORS[i % DEVICE_COLORS.length] }} />
            ))}
          </div>
          <div className="flex flex-col gap-2 text-sm">
            {rows.map((r, i) => (
              <div key={r.key[0]} className="flex justify-between gap-2">
                <span className="capitalize">
                  <span
                    className="mr-1.5 inline-block h-2 w-2 rounded-full"
                    style={{ background: DEVICE_COLORS[i % DEVICE_COLORS.length] }}
                  />
                  {r.key[0]} · {rate(r.sessions, total)}
                </span>
                <span className="text-sub">action rate {rate(r.keyEvents, r.sessions, 1)}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

function Countries({ range }: { range: number }) {
  const { data } = useApi<{ rows: RollupRow[] }>(`/api/v1/site/traffic/breakdown?by=country&days=${range}&limit=6`);
  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <h2 className="mb-3 font-display text-base font-bold text-ink">Countries</h2>
      {!data ? (
        <Spinner />
      ) : data.rows.length === 0 ? (
        <p className="text-sub">No visits in this window.</p>
      ) : (
        <div className="flex flex-col gap-2">
          {data.rows.map((r) => {
            const d = change(r.sessions, r.prevSessions);
            const code = r.key[0];
            return (
              <div key={code} className="grid grid-cols-[1fr_70px_60px] gap-2 text-sm">
                <span className="truncate">{/^[A-Z]{2}$/.test(code) ? countryName(code) : code}</span>
                <span className="text-right tabular-nums text-sub">{short(r.sessions)}</span>
                <span className={cn("text-right font-semibold", d === null ? "text-faint" : d.good ? "text-good" : "text-bad")}>
                  {d?.text ?? "new"}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

function NewAndReturning({ totals }: { totals: Totals }) {
  const fresh = Math.min(totals.newUsers, totals.users);
  const back = Math.max(0, totals.users - fresh);
  const share = totals.users > 0 ? fresh / totals.users : 0;
  const R = 34;
  const C = 2 * Math.PI * R;
  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <h2 className="mb-3 font-display text-base font-bold text-ink">New and returning</h2>
      {totals.users === 0 ? (
        <p className="text-sub">No visitors in this window.</p>
      ) : (
        <div className="flex items-center gap-4">
          <svg width="88" height="88" viewBox="0 0 88 88" aria-hidden>
            <circle cx="44" cy="44" r={R} fill="none" stroke="#f59e0b" strokeWidth="12" />
            <circle
              cx="44"
              cy="44"
              r={R}
              fill="none"
              stroke="#4f46e5"
              strokeWidth="12"
              strokeDasharray={`${C * share} ${C}`}
              transform="rotate(-90 44 44)"
            />
          </svg>
          <div className="flex flex-col gap-1.5 text-sm">
            <span>
              <b>{rate(fresh, totals.users)}</b> new visitors
            </span>
            <span>
              <b>{rate(back, totals.users)}</b> came back
            </span>
            <span className="text-[13px] text-sub">{short(totals.users)} visitors in all</span>
          </div>
        </div>
      )}
    </section>
  );
}

interface AnalyticsProperty {
  property: string;
  propertyId: string;
  name: string;
}

interface AnalyticsAccount {
  account: string;
  name: string;
  properties: AnalyticsProperty[];
}

function TrafficPropertyPicker({
  current,
  onCancel,
  onPicked,
}: {
  current: string | null;
  onCancel?: () => void;
  onPicked: () => Promise<void>;
}) {
  const { data, error } = useApi<{ accounts: AnalyticsAccount[] }>("/api/v1/site/google/analytics/properties");
  const [busy, setBusy] = useState(false);
  const [pickError, setPickError] = useState<string | null>(null);
  const accounts = data?.accounts ?? [];
  return (
    <PickerShell
      title="Which Analytics property measures this site?"
      hint="Google Analytics does not say which website a property belongs to, so pick the one for this site. Meelu brings in no data until you do."
      loading={!data && !error}
      error={pickError ?? error}
      onCancel={onCancel}
    >
      {accounts.flatMap((account) =>
        account.properties.map((p) => (
          <PropertyOption
            key={p.property}
            label={p.name || p.property}
            detail={p.property === current ? `${account.name} · current` : account.name}
            badge={p.propertyId}
            disabled={busy}
            onPick={async () => {
              setBusy(true);
              setPickError(null);
              try {
                await api("/api/v1/site/traffic/property", { method: "PUT", body: { property: p.property } });
                await onPicked();
              } catch (e) {
                setPickError(e instanceof Error ? e.message : "Could not save the property");
              } finally {
                setBusy(false);
              }
            }}
          />
        )),
      )}
      {data && accounts.every((a) => a.properties.length === 0) && (
        <p className="text-sm text-sub">This Google account has no Analytics properties. Connect another account in Settings.</p>
      )}
    </PickerShell>
  );
}
