"use client";

import { useCallback, useMemo, useState } from "react";
import Link from "next/link";
import { Search as SearchIcon } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Chip, Page, useAskMeelu } from "@/components/page";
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
import { plainChips } from "@/features/prompt-chips/lib";
import {
  PickerShell,
  PropertyOption,
  SyncProgress,
  SyncStatus,
  useGoogleSources,
  useSyncJobs,
} from "@/features/google-sync/google-sync";
import { api, useApi, usePagedApi, useCurrentSite } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";
import type { SiteProfile } from "@/lib/types";
import { normalizeDomain, topTenCounts, useComparison } from "../competitors/compare";
import { KeywordsSection } from "./keywords";
import { PagesSection } from "./pages-table";
import {
  MAX_COMPARE_PAGES,
  SELECTED_COLORS,
  normalizeKeyword,
  short,
  shortPath,
  stripSlash,
  type Competitor,
  type QueriesResponse,
  type SearchOverview,
  type SeoSuggestionRow,
  type SeriesPoint,
  type SeriesResponse,
  type TrackedOverview,
} from "./shared";

type MetricKey = "clicks" | "impressions" | "ctr" | "position";

const METRICS: Record<MetricKey, { label: string; color: string; fmt: (v: number) => string; lowerBetter?: boolean }> = {
  clicks: { label: "Clicks", color: "#4f46e5", fmt: short },
  impressions: { label: "Times shown on Google", color: "#f59e0b", fmt: short },
  ctr: { label: "Click rate", color: "#10b981", fmt: (v) => `${(v * 100).toFixed(1)}%` },
  position: { label: "Average position", color: "#ef4444", fmt: (v) => v.toFixed(1), lowerBetter: true },
};

const ASK_CHIPS = plainChips([
  "Which pages lost clicks this month?",
  "Which searches am I almost on page 1 for?",
  "Which searches show my site but get few clicks?",
]);

export default function SearchPage() {
  const { data: overview, error, refresh } = useApi<SearchOverview>("/api/v1/site/search-data");
  const { data: site } = useApi<SiteProfile>("/api/v1/site");
  const google = useGoogleSources();
  const gsc = google.find("search-console");
  const refreshGoogle = google.refresh;
  const refreshAll = useCallback(() => {
    void refresh();
    void refreshGoogle();
  }, [refresh, refreshGoogle]);
  const sync = useSyncJobs("/api/v1/site/search-data", refreshAll);
  const [changingProperty, setChangingProperty] = useState(false);
  const connected = gsc?.connected === true;
  const showPicker = connected && !sync.active && (!gsc?.property || changingProperty);

  const [range, setRange] = useState(28);
  const [selected, setSelected] = useState<string[]>([]);
  const period = periodOf(range);

  const toggle = (url: string) =>
    setSelected((prev) => {
      const at = prev.findIndex((s) => stripSlash(s) === stripSlash(url));
      if (at >= 0) return prev.filter((_, i) => i !== at);
      return prev.length >= MAX_COMPARE_PAGES ? prev : [...prev, url];
    });

  return (
    <PageEnter>
      <Page
        title="SEO"
        subtitle={`See how people find ${site?.domain ?? "your site"} on Google. Meelu updates this every day from Search Console.`}
        askAction="ask-seo"
        askTitle="Ask Meelu — Search"
        askChips={ASK_CHIPS}
        askHint="Ask about your Google search data."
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

        <SyncProgress sync={sync} noun="search data" />
        <SyncStatus sync={sync} />
        {showPicker && (
          <SearchPropertyPicker
            current={gsc?.property ?? null}
            onCancel={gsc?.property ? () => setChangingProperty(false) : undefined}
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
            icon={SearchIcon}
            title={connected ? "Your search data is on its way" : "Connect Search Console to see this page"}
            hint={
              connected
                ? "The first sync brings in 16 months of Google search data, and after that Meelu updates it every day."
                : "Search Console records the Google searches that show your site. Connect it in Settings and Meelu will bring in 16 months of data."
            }
            action={
              connected ? undefined : (
                <Link
                  href={CONNECTIONS_HREF}
                  className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi"
                >
                  Connect Search Console
                </Link>
              )
            }
          />
        )}

        {overview?.hasData && (
          <>
            {overview.operatingBlind && (
              <div className="rounded-2xl border border-warn/40 bg-[#fffbeb] p-3 text-sm text-ink">
                Google rarely shows this site so far, so the numbers below are small. Ignore the ups and downs until more
                data comes in.
              </div>
            )}
            <ChartCard range={range} onRange={setRange} selected={selected} />
            <div className="flex flex-wrap items-start gap-5">
              <AlmostPageOne />
              <CompetitorsCard />
            </div>
            <KeywordsSection range={range} phrase={period.phrase} domain={site?.domain} />
            <PagesSection
              range={range}
              phrase={period.phrase}
              selected={selected}
              onToggle={toggle}
              canInspect={connected && !!gsc?.property}
              indexation={overview.indexation}
            />
          </>
        )}
      </Page>
    </PageEnter>
  );
}

function delta(key: MetricKey, cur: number | null, prev: number | null): { text: string | null; good: boolean | null } {
  if (cur === null || prev === null) return { text: null, good: null };
  if (key === "position") {
    const d = cur - prev;
    if (Math.abs(d) < 0.05) return { text: "same as before", good: null };
    return { text: `${Math.abs(d).toFixed(1)} ${d < 0 ? "better" : "worse"} vs previous`, good: d < 0 };
  }
  if (key === "ctr") {
    const d = (cur - prev) * 100;
    return { text: `${d >= 0 ? "+" : "−"}${Math.abs(d).toFixed(1)} pts vs previous`, good: d >= 0 };
  }
  if (!prev) return { text: null, good: null };
  const p = Math.round(((cur - prev) / prev) * 100);
  return { text: `${p >= 0 ? "+" : "−"}${Math.abs(p)}% vs previous`, good: p >= 0 };
}

function ChartCard({
  range,
  onRange,
  selected,
}: {
  range: number;
  onRange: (d: number) => void;
  selected: string[];
}) {
  const [metric, setMetric] = useState<MetricKey>("clicks");
  const pagesParam = selected.join(",");
  const { data: series } = useApi<SeriesResponse>(
    `/api/v1/site/search-data/series?days=${range}${pagesParam ? `&pages=${encodeURIComponent(pagesParam)}` : ""}`,
  );
  const withPrevious = range * 2 <= MAX_HISTORY_DAYS;
  const { data: doubled } = useApi<SeriesResponse>(
    withPrevious ? `/api/v1/site/search-data/series?days=${range * 2}` : null,
  );
  const { data: allPages } = useApi<SeriesResponse>(
    selected.length > 0 ? `/api/v1/site/search-data/series?days=${range}` : null,
  );
  const { data: queries } = useApi<QueriesResponse>(`/api/v1/site/search-data/queries?days=${range}&limit=1`);

  const mt = METRICS[metric];
  const all = selected.length === 0 ? series?.series[0] : allPages?.series[0];
  const labels = useMemo(() => (series?.series[0]?.points ?? []).map((p) => p.day), [series]);
  const { markers, days } = usePageChangeMarkers(labels);

  const chartSeries: ChartSeries[] = useMemo(() => {
    if (!series) return [];
    const value = (p: SeriesPoint) => p[metric] ?? null;
    const out: ChartSeries[] = [];
    if (all) {
      out.push({ name: selected.length ? "All pages" : "This period", color: mt.color, values: all.points.map(value) });
      const prev = doubled?.series[0]?.points ?? [];
      if (selected.length === 0 && prev.length >= range * 2) {
        out.push({ name: "Previous period", color: "#94a3b8", dashed: true, values: prev.slice(0, range).map(value) });
      }
    }
    series.series.forEach((g) => {
      if (!g.page) return;
      const at = selected.findIndex((s) => stripSlash(s) === stripSlash(g.page as string));
      out.push({ name: shortPath(g.page), color: SELECTED_COLORS[Math.max(0, at)], values: g.points.map(value) });
    });
    return out;
  }, [series, doubled, selected, metric, mt.color, all, range]);

  const current = series?.current;
  const previous = series?.previous;

  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-3.5 flex flex-col-reverse gap-3">
        <div role="group" aria-label="Chart metric" className="grid grid-cols-[repeat(auto-fit,minmax(150px,1fr))] gap-2.5">
          {(Object.keys(METRICS) as MetricKey[]).map((key) => {
            const cur = current?.[key] ?? null;
            const d = delta(key, cur, previous?.[key] ?? null);
            return (
              <MetricTile
                key={key}
                label={METRICS[key].label}
                color={METRICS[key].color}
                value={cur === null ? "—" : METRICS[key].fmt(cur)}
                delta={d.text}
                good={d.good}
                active={metric === key}
                onClick={() => setMetric(key)}
              />
            );
          })}
          <MetricTile
            label="Searches you appear for"
            color="#8b5cf6"
            value={queries ? queries.total.toLocaleString() : "—"}
            delta="see them in Keywords"
            good={null}
            href="#keywords"
          />
        </div>
        <div className="self-end">
          <PeriodPicker value={range} onChange={onRange} />
        </div>
      </div>
      <div className="mb-1.5 flex flex-wrap justify-between gap-3 text-[13px] text-sub">
        <span>
          <b className="text-ink">{mt.label}</b> per day{mt.lowerBetter ? " · lower is better" : ""}
          {selected.length > 0 ? ` · ${selected.length} page${selected.length === 1 ? "" : "s"} compared` : ""}
        </span>
        <ChartLegend items={chartSeries.map((s) => ({ label: s.name, color: s.color, dashed: s.dashed }))} />
      </div>
      {!series ? (
        <Spinner />
      ) : chartSeries.length === 0 ? (
        <p className="py-8 text-center text-sm text-sub">No data in this window.</p>
      ) : (
        <LineChart labels={labels} series={chartSeries} format={mt.fmt} invert={mt.lowerBetter} markers={markers} />
      )}
      {days.length > 0 && (
        <div className="mt-2.5 flex flex-col gap-1 text-[13px] text-[#334155]">
          {days.slice(-6).map((d) => (
            <span key={d.day} className="flex items-baseline gap-2">
              <span className="w-3.5 shrink-0 -translate-y-[3px]" style={{ borderTop: `2px dashed ${PAGE_CHANGE_COLOR}` }} />
              <b className="min-w-12">{formatDate(d.day).replace(/, \d{4}$/, "")}</b>
              {d.text}
            </span>
          ))}
        </div>
      )}
    </section>
  );
}

function AlmostPageOne() {
  const ask = useAskMeelu();
  const { data } = useApi<QueriesResponse>("/api/v1/site/search-data/queries?view=striking&limit=6");
  const { data: suggestions } = usePagedApi<SeoSuggestionRow>("/api/v1/site/seo/suggestions?state=open&page_size=100");
  const { data: tracked } = useApi<TrackedOverview>("/api/v1/site/seo/tracked");
  const volumes = new Map((tracked?.keywords ?? []).map((t) => [normalizeKeyword(t.keyword), t.volume ?? null]));

  const matchFor = (q: string) => {
    const key = normalizeKeyword(q);
    return (
      (suggestions?.data ?? []).find((s) => s.keyword && normalizeKeyword(s.keyword) === key) ??
      (suggestions?.data ?? []).find((s) => normalizeKeyword(s.title).includes(key)) ??
      null
    );
  };

  return (
    <section className="min-w-0 flex-[1_1_420px] rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-display text-lg font-bold text-ink">Almost on page 1</h2>
        <Chip className="bg-accent-soft text-accent-hi">Quickest wins</Chip>
      </div>
      <p className="mb-3.5 text-sub">
        Google shows you at about position 8 to 15 for these searches, which is the bottom of page 1 or the top of page 2.
      </p>
      {!data ? (
        <Spinner />
      ) : data.rows.length === 0 ? (
        <p className="text-sub">No search sits just below page 1 right now.</p>
      ) : (
        <div className="flex flex-col gap-2.5">
          {data.rows.map((r) => {
            const s = matchFor(r.query);
            const volume = volumes.get(normalizeKeyword(r.query));
            return (
              <div key={r.query} className="flex items-start gap-3 rounded-xl border border-panel2 p-3">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#fffbeb] font-display text-base font-bold text-warn">
                  #{r.position == null ? "—" : Math.round(r.position)}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="font-semibold text-ink">{r.query}</div>
                  <div className="mb-1.5 text-[13px] text-faint">
                    {volume ? `${volume.toLocaleString()} searches / month · ` : ""}shown {r.impressions.toLocaleString()} times
                    {r.page ? ` · ranking page ${shortPath(r.page)}` : ""}
                    {r.inlinks !== null ? ` · ${r.inlinks} of your pages link to it` : ""}
                  </div>
                  {s ? (
                    <>
                      <div className="text-[13px] text-[#334155]">
                        <span className="text-faint">Why not higher:</span> {s.evidence}
                      </div>
                      <div className="mt-0.5 text-[13px] text-[#3730a3]">
                        <b>Meelu suggests:</b> {s.suggestion}{" "}
                        <Link href="/dashboard/suggestions" className="whitespace-nowrap font-semibold">
                          Review →
                        </Link>
                      </div>
                    </>
                  ) : (
                    <button
                      type="button"
                      onClick={() =>
                        ask({
                          askAction: "ask-seo",
                          askTitle: `Ask Meelu — ${r.query}`,
                          taskKey: `near:${r.query}`,
                          autoStart: `I rank around position ${r.position?.toFixed(1) ?? "?"} for "${r.query}"${r.page ? ` with ${r.page}` : ""}. Look at what ranks above me and tell me in plain words why I am not higher and what I could change.`,
                        })
                      }
                      className="text-[13px] font-semibold text-accent-hi hover:underline cursor-pointer"
                    >
                      Ask Meelu why it is not higher →
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

function CompetitorsCard() {
  const site = useCurrentSite();
  const { data: competitors } = useApi<Competitor[]>("/api/v1/site/seo/competitors");
  const { data: tracked } = useApi<TrackedOverview>("/api/v1/site/seo/tracked");
  const { comparison } = useComparison();
  const list = competitors ?? [];
  const yours = new Map(
    (tracked?.keywords ?? []).map((t) => [t.keyword.toLowerCase().trim(), t.position ? Math.round(t.position) : null]),
  );
  const counts = comparison ? topTenCounts(comparison, yours) : null;
  const total = comparison?.keywords.length ?? 0;
  const bars = counts
    ? [
        { name: "You", n: counts.get("__you__") ?? 0, you: true },
        ...list.map((c) => ({ name: c.domain, n: counts.get(normalizeDomain(c.domain)) ?? 0, you: false })),
      ].sort((a, b) => b.n - a.n)
    : [];

  return (
    <section className="min-w-0 flex-[1_1_360px] rounded-2xl border border-edge bg-panel p-5">
      <h2 className="mb-1 font-display text-lg font-bold text-ink">You vs competitors</h2>
      {list.length === 0 ? (
        <p className="text-sub">
          No competitors saved yet. <Link href="/dashboard/competitors">Add the sites you compete with →</Link>
        </p>
      ) : counts && site ? (
        <>
          <p className="mb-4 text-sub">
            This counts how many of your {total} tracked searches each site ranks on Google&apos;s first page for, from Search Console for you and from monthly ranking data for competitors.{" "}
            <Link href="/dashboard/competitors">All competitors →</Link>
          </p>
          <div className="flex flex-col gap-3.5">
            {bars.map((b) => (
              <div key={b.name}>
                <div className="mb-1.5 flex justify-between">
                  <span className={b.you ? "font-bold text-ink" : "font-medium text-ink"}>{b.name}</span>
                  <span className="text-sub">
                    {b.n} of {total}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded bg-panel2">
                  <div
                    className="h-full rounded"
                    style={{ width: `${total ? (b.n / total) * 100 : 0}%`, background: b.you ? "#4f46e5" : "#94a3b8" }}
                  />
                </div>
              </div>
            ))}
          </div>
        </>
      ) : (
        <>
          <p className="mb-3 text-sub">
            {list.length} saved. Compare your tracked searches with theirs on the{" "}
            <Link href="/dashboard/competitors" className="font-semibold">
              Competitors page →
            </Link>
          </p>
          <div className="flex flex-wrap gap-1.5">
            {list.slice(0, 8).map((c) => (
              <span key={c.id} className="rounded-full border border-edge bg-bg px-2.5 py-0.5 text-[13px] text-ink">
                {c.domain}
              </span>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

interface SearchConsoleProperty {
  siteUrl: string;
  permissionLevel: string;
}

function SearchPropertyPicker({
  current,
  onCancel,
  onPicked,
}: {
  current: string | null;
  onCancel?: () => void;
  onPicked: () => Promise<void>;
}) {
  const { data, error } = useApi<{ properties: SearchConsoleProperty[]; matching: SearchConsoleProperty[] }>(
    "/api/v1/site/google/search-console/properties",
  );
  const [busy, setBusy] = useState(false);
  const [pickError, setPickError] = useState<string | null>(null);
  const shown = data ? (data.matching.length > 0 ? data.matching : data.properties) : [];
  const hint = !data
    ? "Loading the properties this Google account can see…"
    : data.matching.length > 1
      ? "Search Console has more than one property for this site, and they can report different numbers, so pick the one you trust."
      : data.matching.length === 1
        ? "One property matches this site, so pick it to start."
        : "No property matches this site's address. Pick the one that reports on this site, or connect a different Google account in Settings.";
  return (
    <PickerShell
      title="Which Search Console property should Meelu use?"
      hint={hint}
      loading={!data && !error}
      error={pickError ?? error}
      onCancel={onCancel}
    >
      {shown.map((p) => (
        <PropertyOption
          key={p.siteUrl}
          label={p.siteUrl}
          detail={p.siteUrl === current ? "current" : undefined}
          badge={p.permissionLevel}
          disabled={busy}
          onPick={async () => {
            setBusy(true);
            setPickError(null);
            try {
              await api("/api/v1/site/search-data/property", { method: "POST", body: { property: p.siteUrl } });
              await onPicked();
            } catch (e) {
              setPickError(e instanceof Error ? e.message : "Could not save the property");
            } finally {
              setBusy(false);
            }
          }}
        />
      ))}
      {data && shown.length === 0 && (
        <p className="text-sm text-sub">This Google account cannot see any Search Console property.</p>
      )}
    </PickerShell>
  );
}
