"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import Link from "next/link";
import { PageEnter } from "@/components/animate";
import { Spinner } from "@/components/ui";
import { AskMeeluButton } from "@/components/page";
import { useSiteHealth } from "@/components/site-health";
import { useSiteSuggestions } from "@/components/suggestions";
import { useSiteDesks } from "@/components/agents";
import { useInsights } from "@/components/insights";
import { CONNECTIONS_HREF } from "@/components/desks";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { compact, daysBetween, pctChange, shortDate, signedPct } from "@/lib/numbers";
import { cn, formatRelative } from "@/lib/utils";
import type { SiteProfile } from "@/lib/types";
import { plainChips } from "@/features/prompt-chips/lib";

const MONTH = 28;
const MEASURE_DAYS = 21;
const MAX_DAYS = 480;
const CHANGES_SHOWN = 6;
const COMPARE_BATCH = 5;

const STARTERS = plainChips([
  "What drove the change in Google clicks?",
  "Which pages grew the most since I started?",
  "What should I focus on next month?",
]);

type Period = "start" | "90" | "30";

interface SearchOverview {
  connected: boolean;
  hasData: boolean;
  lastDay?: string | null;
}

interface TrafficOverview {
  connected: boolean;
  hasData: boolean;
}

interface SearchPoint {
  day: string;
  clicks: number;
}

interface SearchSeries {
  hasData: boolean;
  lastDay: string | null;
  series: { page: string | null; points: SearchPoint[] }[];
}

interface TrafficPoint {
  day: string;
  users: number;
  keyEvents: number;
}

interface TrafficSeries {
  lastDay: string | null;
  points: TrafficPoint[];
}

interface PageVersion {
  id: string;
  url: string;
  capturedAt: string;
  changedFields: string[];
  status?: number | null;
}

interface BacklinkSummary {
  linkingSites: number;
  fetchedAt?: string | null;
}

function addDays(day: string, n: number): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

function sumBetween<T extends { day: string }>(points: T[], from: string, to: string, pick: (p: T) => number): number {
  return points.reduce((total, p) => (p.day >= from && p.day <= to ? total + pick(p) : total), 0);
}

function windowSums<T extends { day: string }>(points: T[], lastDay: string, span: number, pick: (p: T) => number) {
  const first = addDays(lastDay, -(span - 1));
  return {
    now: sumBetween(points, addDays(lastDay, -(MONTH - 1)), lastDay, pick),
    before: sumBetween(points, first, addDays(first, MONTH - 1), pick),
  };
}

function weekly(points: SearchPoint[]): number[] {
  const weeks: number[] = [];
  for (let i = points.length; i > 0; i -= 7) {
    weeks.unshift(points.slice(Math.max(0, i - 7), i).reduce((t, p) => t + p.clicks, 0));
  }
  return weeks;
}

function pathOf(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname + u.search || "/";
  } catch {
    return url;
  }
}

const FIELD_WORDS: Record<string, string> = {
  title: "new title in Google",
  meta_description: "new description in Google",
  h1: "new main heading",
  headings: "headings changed",
  body: "text changed",
  static: "text changed",
  robots: "Google visibility setting changed",
  canonical: "main-version setting changed",
  redirect: "now redirects elsewhere",
  schema: "structured data changed",
  links: "links to other pages changed",
};

function describe(v: PageVersion): string {
  const f = v.changedFields;
  if (f.includes("removed")) return "page removed";
  if (f.includes("returned")) return "page came back";
  if (f.includes("new")) return "new page";
  if (f.includes("status")) return v.status && v.status >= 400 ? `started returning an error (${v.status})` : "page status changed";
  const words = [...new Set(f.map((x) => FIELD_WORDS[x]).filter(Boolean))];
  return words.length > 0 ? words.slice(0, 2).join(", ") : "page changed";
}

interface ChangeResult {
  text: string;
  tone: "good" | "bad" | "neutral";
}

function measure(points: SearchPoint[] | undefined, changedDay: string, lastDay: string | null): ChangeResult {
  const ready = addDays(changedDay, MEASURE_DAYS);
  if (!lastDay || ready > addDays(lastDay, 1)) {
    return { text: `measuring until ${shortDate(ready)}`, tone: "neutral" };
  }
  const pts = points ?? [];
  const before = sumBetween(pts, addDays(changedDay, -MEASURE_DAYS), addDays(changedDay, -1), (p) => p.clicks);
  const after = sumBetween(pts, changedDay, addDays(changedDay, MEASURE_DAYS - 1), (p) => p.clicks);
  if (before === 0 && after === 0) return { text: "no Google clicks either side", tone: "neutral" };
  if (before === 0) return { text: `${after.toLocaleString()} clicks, from none`, tone: "good" };
  if (after >= before * 2) return { text: `${(after / before).toFixed(1)}× clicks`, tone: "good" };
  const pct = pctChange(after, before) ?? 0;
  return { text: `${signedPct(pct)} clicks`, tone: pct > 5 ? "good" : pct < -5 ? "bad" : "neutral" };
}

export default function ReportPage() {
  const { data: site, loading } = useApi<SiteProfile | null>("/api/v1/site");
  if (loading) return <Spinner />;
  if (!site) {
    return <p className="text-sm text-sub">Add a website in the sidebar picker. Then you see its progress here.</p>;
  }
  return <Report site={site} />;
}

function Report({ site }: { site: SiteProfile }) {
  const { data: search, loading: searchLoading } = useApi<SearchOverview>("/api/v1/site/search-data");
  const { data: traffic, loading: trafficLoading } = useApi<TrafficOverview>("/api/v1/site/traffic?days=28");
  const started = new Date(site.createdAt);
  const age = Math.max(0, daysBetween(started, new Date()));

  if ((searchLoading && !search) || (trafficLoading && !traffic)) return <Spinner />;

  const hasData = Boolean(search?.hasData || traffic?.hasData);
  const mode = !hasData ? "new" : age < MONTH ? "early" : "full";

  return (
    <PageEnter>
      <div data-full-bleed className="mx-auto flex w-full max-w-[860px] flex-col gap-7">
        {mode === "new" ? (
          <JustAdded site={site} age={age} search={search} traffic={traffic} />
        ) : (
          <Story site={site} age={age} early={mode === "early"} searchHasData={Boolean(search?.hasData)} trafficHasData={Boolean(traffic?.hasData)} />
        )}
      </div>
    </PageEnter>
  );
}

function TopLine({ site, note, children }: { site: SiteProfile; note: string; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-sub">
      <span>
        <Link href="/dashboard" className="font-semibold text-accent-hi">
          ← Home
        </Link>{" "}
        · <b className="text-ink">{site.domain}</b> · {note}
      </span>
      <span className="flex flex-wrap items-center gap-2">
        {children}
        <AskMeeluButton
          askAction="ask-analytics"
          askTitle="Ask Meelu — Progress report"
          askChips={STARTERS}
          askHint="Ask what changed and why, or what to do next."
        />
      </span>
    </div>
  );
}

function Hero({ num, text, sentence, children }: { num: string; text: string; sentence: string; children?: ReactNode }) {
  return (
    <section>
      <h1 className="font-display text-[40px] font-extrabold leading-[1.05] tracking-[-0.03em] text-ink sm:text-[54px]">
        <em className="not-italic text-accent">{num}</em> {text}
      </h1>
      <p className="mt-3 max-w-[680px] text-lg text-sub">{sentence}</p>
      {children}
    </section>
  );
}

function TrioCard({ label, big, line, href, color }: { label: string; big: string; line: string; href: string; color?: string }) {
  return (
    <Link
      href={href}
      className="block rounded-[20px] border border-edge bg-panel p-5 text-ink transition hover:-translate-y-0.5 hover:border-accent/40"
    >
      <div className="text-[13px] text-faint">{label}</div>
      <div className="font-display text-[34px] font-extrabold leading-tight" style={{ color }}>
        {big}
      </div>
      <div className="text-[13px] text-sub">{line}</div>
    </Link>
  );
}

function NeedsStrip({ title, line, href }: { title: string; line: string; href: string }) {
  return (
    <div className="flex flex-wrap items-center gap-3.5 rounded-[18px] border border-[#fde68a] bg-[#fffbeb] px-[18px] py-4">
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-warn font-bold text-white" aria-hidden>
        !
      </span>
      <div className="min-w-0 flex-1">
        <b className="text-ink">{title}</b>
        <div className="text-sm text-[#78350f]">{line}</div>
      </div>
      <Link
        href={href}
        className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi"
      >
        Open
      </Link>
    </div>
  );
}

function useNeeds() {
  const { suggestions } = useSiteSuggestions();
  const high = suggestions.filter((s) => s.impact === "High");
  const top = (high.length > 0 ? high : suggestions).slice(0, 2);
  return { count: high.length > 0 ? high.length : suggestions.length, top, total: suggestions.length };
}

function Chart({ values, from }: { values: number[]; from: string }) {
  if (values.length < 2) return null;
  const w = 1000;
  const h = 170;
  const max = Math.max(...values, 1);
  const pts = values.map((v, i) => [(i * w) / (values.length - 1), h - 10 - (v / max) * (h - 30)] as const);
  const line = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
  const [ex, ey] = pts[pts.length - 1];
  return (
    <div className="mt-6">
      <svg viewBox={`0 0 ${w} ${h}`} className="h-[170px] w-full" preserveAspectRatio="none" role="img" aria-label="Google clicks per week">
        <path d={`${line} L${w} ${h} L0 ${h} Z`} fill="var(--color-accent-soft)" />
        <path d={line} fill="none" stroke="var(--color-accent)" strokeWidth="3" vectorEffect="non-scaling-stroke" />
        <circle cx={ex} cy={ey} r="6" fill="var(--color-accent)" />
      </svg>
      <div className="mt-1 flex justify-between text-xs text-faint">
        <span>{from}</span>
        <span>Google clicks per week</span>
        <span>Today</span>
      </div>
    </div>
  );
}

function Story({
  site,
  age,
  early,
  searchHasData,
  trafficHasData,
}: {
  site: SiteProfile;
  age: number;
  early: boolean;
  searchHasData: boolean;
  trafficHasData: boolean;
}) {
  const [period, setPeriod] = useState<Period>("start");
  const windowDays = early ? MONTH : period === "start" ? Math.max(age, MONTH) : Number(period);
  const span = Math.min(MAX_DAYS, early ? MAX_DAYS : windowDays + MONTH);
  const { data: series } = useApi<SearchSeries>(searchHasData ? `/api/v1/site/search-data/series?days=${span}` : null);
  const { data: traffic } = useApi<TrafficSeries>(trafficHasData ? `/api/v1/site/traffic/series?days=${span}` : null);
  const health = useSiteHealth();
  const needs = useNeeds();
  const startDay = site.createdAt.slice(0, 10);
  const comparedFrom = early ? MONTH * 2 : span;

  const clickPoints = useMemo(() => series?.series[0]?.points ?? [], [series]);
  const clicks = series?.lastDay ? windowSums(clickPoints, series.lastDay, comparedFrom, (p) => p.clicks) : null;
  const users = traffic?.lastDay ? windowSums(traffic.points, traffic.lastDay, comparedFrom, (p) => p.users) : null;
  const signups = traffic?.lastDay ? windowSums(traffic.points, traffic.lastDay, comparedFrom, (p) => p.keyEvents) : null;

  const headline = clicks ?? users;
  const headPct = headline ? pctChange(headline.now, headline.before) : null;
  const unit = clicks ? "Google clicks" : "visitors";
  const sinceText = early
    ? "the month before"
    : period === "start"
      ? `when Meelu started on ${shortDate(startDay)}`
      : period === "90"
        ? "three months ago"
        : "the month before";

  const num = headPct === null ? (headline ? compact(headline.now) : "—") : signedPct(headPct);
  const text =
    headPct === null
      ? `${unit} in the last 28 days.`
      : headPct >= 0
        ? clicks
          ? "more people find you on Google."
          : "more visitors to your site."
        : clicks
          ? "fewer people find you on Google."
          : "fewer visitors to your site.";
  const readyOn = shortDate(addDays(startDay, MONTH));
  const sentence = headline
    ? `You got ${headline.now.toLocaleString()} ${unit} in the last 28 days${headline.before ? `, compared with ${headline.before.toLocaleString()} ${sinceText}.` : ", and Meelu has nothing to compare it with yet."}${
        early ? ` Until ${readyOn}, Meelu compares each month with the month before, and after that it compares with the day it started.` : ""
      }`
    : "Meelu is reading your data.";

  const chartPoints = early ? clickPoints : clickPoints.slice(-windowDays);
  const note = early
    ? `day ${age + 1} of your first ${MONTH}`
    : period === "start"
      ? `since ${shortDate(startDay)}`
      : `last ${period} days`;

  const trend = (s: { now: number; before: number } | null, label: string) => {
    if (!s) return { big: "—", line: "Connect Google Analytics", color: undefined };
    const p = pctChange(s.now, s.before);
    return {
      big: p === null ? compact(s.now) : signedPct(p),
      line: `${compact(s.now)} ${label} in 28 days${s.before ? `, from ${compact(s.before)}` : ""}`,
      color: p === null ? undefined : p >= 0 ? "#047857" : "#b91c1c",
    };
  };
  const visitorsCard = trend(users, "visitors");
  const signupsCard = trend(signups, "signups");

  return (
    <>
      <TopLine site={site} note={note}>
        {!early && (
          <div role="group" aria-label="Period" className="flex rounded-[10px] border border-edge2 bg-panel p-0.5">
            {(
              [
                ["start", "Since start"],
                ["90", "90 days"],
                ["30", "30 days"],
              ] as [Period, string][]
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setPeriod(id)}
                aria-pressed={period === id}
                className={cn(
                  "min-h-8 rounded-[8px] px-3 text-[13px] font-semibold cursor-pointer",
                  period === id ? "bg-accent-soft text-accent-hi" : "text-sub hover:text-ink",
                )}
              >
                {label}
              </button>
            ))}
          </div>
        )}
      </TopLine>

      <Hero num={num} text={text} sentence={sentence}>
        {clicks && <Chart values={weekly(chartPoints)} from={chartPoints[0] ? shortDate(chartPoints[0].day) : ""} />}
      </Hero>

      <div className="grid grid-cols-[repeat(auto-fit,minmax(220px,1fr))] gap-3.5">
        <TrioCard label="Visitors" href="/dashboard/traffic" {...visitorsCard} />
        <TrioCard label="Signups" href="/dashboard/traffic" {...signupsCard} />
        <TrioCard
          label="Site health"
          href="/dashboard/site-health"
          big={health.score === null ? "—" : String(health.score)}
          line={health.checked ? `${health.problems} problems open, ${health.serious} serious` : "not checked yet"}
          color="#4f46e5"
        />
      </div>

      {needs.total > 0 && (
        <NeedsStrip
          title={`${needs.count} ${needs.count === 1 ? "thing needs" : "things need"} you`}
          line={needs.top.map((s) => s.title).join(" · ")}
          href="/dashboard/suggestions"
        />
      )}

      <WhatChanged site={site} lastDay={series?.lastDay ?? null} hasSearch={searchHasData} />

      <QuietLine />
    </>
  );
}

function WhatChanged({ site, lastDay, hasSearch }: { site: SiteProfile; lastDay: string | null; hasSearch: boolean }) {
  const since = new Date(new Date(site.createdAt).getTime() + 86_400_000).toISOString();
  const { data, loading } = usePagedApi<PageVersion>(
    `/api/v1/site/page-versions?since=${encodeURIComponent(since)}&pageSize=50`,
  );
  const changes = useMemo(() => {
    const seen = new Set<string>();
    const out: PageVersion[] = [];
    for (const v of data?.data ?? []) {
      if (seen.has(v.url)) continue;
      seen.add(v.url);
      out.push(v);
      if (out.length === CHANGES_SHOWN) break;
    }
    return out;
  }, [data]);

  const [measured, setMeasured] = useState<Record<string, SearchPoint[]>>({});
  const urlsKey = changes.map((c) => c.url).join("\n");
  const earliest = changes.reduce((min, c) => (c.capturedAt < min ? c.capturedAt : min), new Date().toISOString());

  useEffect(() => {
    if (!hasSearch || !lastDay || !urlsKey) return;
    const urls = urlsKey.split("\n");
    const span = Math.min(MAX_DAYS, Math.max(7, daysBetween(new Date(earliest), new Date(`${lastDay}T00:00:00Z`)) + MEASURE_DAYS + 2));
    let cancelled = false;
    const batches: string[][] = [];
    for (let i = 0; i < urls.length; i += COMPARE_BATCH) batches.push(urls.slice(i, i + COMPARE_BATCH));
    Promise.all(
      batches.map((batch) =>
        api<SearchSeries>(
          `/api/v1/site/search-data/series?days=${span}&pages=${encodeURIComponent(batch.join(","))}`,
        ).then((res) => batch.map((url, i) => [url, res.series[i]?.points ?? []] as const)),
      ),
    )
      .then((pairs) => {
        if (!cancelled) setMeasured(Object.fromEntries(pairs.flat()));
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [hasSearch, lastDay, urlsKey, earliest]);

  return (
    <section>
      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-display text-xl font-bold text-ink">What changed on your site</h2>
        <span className="text-[13px] text-faint">from Meelu&apos;s crawls · results after 3 weeks</span>
      </div>
      <div>
        {loading && !data && <Spinner />}
        {changes.map((c) => {
          const day = c.capturedAt.slice(0, 10);
          const result = hasSearch
            ? measure(measured[c.url], day, lastDay)
            : { text: "connect Search Console to measure", tone: "neutral" as const };
          return (
            <div key={c.id} className="flex flex-wrap items-baseline gap-3.5 border-t border-[#eef2f7] py-3.5">
              <span className="w-14 shrink-0 text-[13px] font-semibold text-faint">{shortDate(c.capturedAt)}</span>
              <div className="min-w-0 flex-1 text-[15px]">
                <b className="break-all text-ink">{pathOf(c.url)}</b> <span className="text-sub">— {describe(c)}</span>
              </div>
              <span
                className={cn(
                  "whitespace-nowrap rounded-full px-3 py-0.5 text-[13px] font-semibold",
                  result.tone === "good"
                    ? "bg-[#ecfdf5] text-good"
                    : result.tone === "bad"
                      ? "bg-[#fef2f2] text-bad"
                      : "bg-panel2 text-sub",
                )}
              >
                {result.text}
              </span>
            </div>
          );
        })}
        {!loading && changes.length === 0 && (
          <div className="border-t border-[#eef2f7] py-3.5 text-sub">
            Nothing has changed yet. Meelu reads your site again every day, and when a page changes it shows up here.
            About 3 weeks later, you can see what the change did.
          </div>
        )}
      </div>
    </section>
  );
}

function QuietLine() {
  const { data: backlinks } = useApi<BacklinkSummary>("/api/v1/site/backlinks/summary");
  const { data: desks } = useSiteDesks();
  const { data: insights } = useInsights();
  const working = (desks ?? []).filter((d) => d.enabled).flatMap((d) => d.agents).length;
  const parts: ReactNode[] = [];
  if (backlinks?.fetchedAt) {
    parts.push(
      <Link key="b" href="/dashboard/backlinks" className="font-semibold text-accent-hi">
        {compact(backlinks.linkingSites)} sites link to you
      </Link>,
    );
  }
  const found = insights?.pagination.total ?? 0;
  if (found > 0) {
    parts.push(
      <Link key="i" href="/dashboard/insights" className="font-semibold text-accent-hi">
        {found} insight{found === 1 ? "" : "s"} from your data
      </Link>,
    );
  }
  parts.push(
    <Link key="a" href="/dashboard/settings" className="font-semibold text-accent-hi">
      {working} agent{working === 1 ? "" : "s"} working
    </Link>,
  );
  return (
    <p className="text-sm leading-[1.9] text-faint">
      Also:{" "}
      {parts.map((p, i) => (
        <span key={i}>
          {i > 0 && " · "}
          {p}
        </span>
      ))}
      .
    </p>
  );
}

function JustAdded({
  site,
  age,
  search,
  traffic,
}: {
  site: SiteProfile;
  age: number;
  search: SearchOverview | null;
  traffic: TrafficOverview | null;
}) {
  const health = useSiteHealth();
  const needs = useNeeds();
  const { data: backlinks } = useApi<BacklinkSummary>("/api/v1/site/backlinks/summary");
  const startDay = site.createdAt.slice(0, 10);
  const serious = needs.top.filter((s) => s.desk === "technical-seo");

  return (
    <>
      <TopLine site={site} note={age === 0 ? "added today" : `added ${formatRelative(site.createdAt)}`} />
      {health.score === null ? (
        <Hero
          num="Reading"
          text={`${site.domain}.`}
          sentence="Meelu is reading your pages for the first time. This is your starting point, and from now on this page shows how your site changes."
        />
      ) : (
        <section>
          <h1 className="font-display text-[40px] font-extrabold leading-[1.05] tracking-[-0.03em] text-ink sm:text-[54px]">
            Your site health is <em className="not-italic text-accent">{health.score}</em>.
          </h1>
          <p className="mt-3 max-w-[680px] text-lg text-sub">
            Meelu read {health.livePages.toLocaleString()} pages of {site.domain}
            {health.lastCrawledAt ? ` ${formatRelative(health.lastCrawledAt)}` : ""}. This is your starting point, and from now
            on this page shows how your site changes.
          </p>
        </section>
      )}

      <div className="grid grid-cols-[repeat(auto-fit,minmax(220px,1fr))] gap-3.5">
        <TrioCard
          label="Problems found"
          href="/dashboard/site-health"
          big={health.checked ? String(health.problems) : "—"}
          line={health.checked ? `${health.serious} serious, from the latest check` : "first check is running"}
          color="#b45309"
        />
        <TrioCard
          label="Sites linking to you"
          href="/dashboard/backlinks"
          big={backlinks?.fetchedAt ? compact(backlinks.linkingSites) : "—"}
          line={backlinks?.fetchedAt ? "from Meelu's backlink data" : "not checked yet"}
        />
        <TrioCard
          label="Suggestions waiting"
          href="/dashboard/suggestions"
          big={String(needs.total)}
          line="from your agents' first runs"
        />
      </div>

      <section className="rounded-[20px] border border-edge bg-panel p-6">
        <h2 className="font-display text-xl font-bold text-ink">See how many people find you on Google</h2>
        <p className="mt-1 text-sub">
          Connect Google to fill this page with up to 16 months of your history. It fills in right away, so you do not have to wait a month.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {[
            { label: "Search Console", connected: search?.connected },
            { label: "Google Analytics", connected: traffic?.connected },
          ].map((c) =>
            c.connected ? (
              <span
                key={c.label}
                className="inline-flex min-h-10 items-center rounded-[10px] border border-good/30 bg-[#ecfdf5] px-4 text-sm font-semibold text-good"
              >
                {c.label} connected · importing
              </span>
            ) : (
              <Link
                key={c.label}
                href={CONNECTIONS_HREF}
                className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2"
              >
                Connect {c.label}
              </Link>
            ),
          )}
        </div>
      </section>

      {health.serious > 0 && (
        <NeedsStrip
          title={`Meelu already found ${health.serious} serious problem${health.serious === 1 ? "" : "s"}`}
          line={serious.length > 0 ? serious.map((s) => s.title).join(" · ") : "You can see them on Site health."}
          href="/dashboard/site-health"
        />
      )}

      <p className="text-sm leading-[1.9] text-faint">
        Your agents will finish their first runs over the next few days, and then suggestions will start to arrive.
        {age < MONTH ? (
          <>
            {" "}
            From <b className="text-ink">{shortDate(addDays(startDay, MONTH))}</b>, this page compares everything with the
            day Meelu started.
          </>
        ) : null}{" "}
        <Link href="/dashboard/settings" className="font-semibold text-accent-hi">
          See your desks
        </Link>
      </p>
    </>
  );
}
