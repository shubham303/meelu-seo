"use client";

import { useEffect, useMemo, useState } from "react";
import { Download, Search as SearchIcon } from "lucide-react";
import { FilterChip } from "@/components/page";
import { Spinner } from "@/components/ui";
import { usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import {
  countryName,
  downloadCsv,
  normalizeKeyword,
  percent,
  short,
  shortPath,
  type KeywordCluster,
  type QueriesResponse,
  type TrackedOverview,
} from "./shared";

type Source = "all" | "gsc" | "tracked" | "brand" | "idea";
type Band = "all" | "top3" | "p1" | "p2" | "deep" | "none";
type SortKey = "k" | "volume" | "adsVolume" | "difficulty" | "clicks" | "impressions" | "ctr" | "position" | "change" | "page" | "topic";

interface Row {
  k: string;
  volume: number | null;
  adsVolume: number | null;
  difficulty: number | null;
  clicks: number | null;
  impressions: number | null;
  ctr: number | null;
  position: number | null;
  change: number | null;
  page: string | null;
  topic: string | null;
  tracked: boolean;
  source: "gsc" | "tracked" | "idea";
}

const GSC_PAGE = 200;

const SOURCES: [Source, string][] = [
  ["all", "All"],
  ["gsc", "In Search Console"],
  ["tracked", "Tracked ★"],
  ["brand", "Your brand name"],
  ["idea", "Ideas"],
];

const BANDS: [Band, string][] = [
  ["all", "Any"],
  ["top3", "Top 3"],
  ["p1", "4–10"],
  ["p2", "11–20 (almost there)"],
  ["deep", "21+"],
  ["none", "Not ranking"],
];

const HEADS: [SortKey, string, boolean][] = [
  ["k", "Keyword", false],
  ["volume", "Clickstream / mo", true],
  ["adsVolume", "Google Ads / mo", true],
  ["difficulty", "Difficulty", true],
  ["clicks", "Clicks", true],
  ["impressions", "Shown", true],
  ["ctr", "Click rate", true],
  ["position", "Position", true],
  ["change", "Change", false],
  ["page", "Your page", false],
  ["topic", "Topic", false],
];

const ASC_FIRST = new Set<SortKey>(["k", "position", "page", "topic"]);

function bandOf(pos: number | null): Band {
  if (pos === null) return "none";
  if (pos <= 3) return "top3";
  if (pos <= 10) return "p1";
  if (pos <= 20) return "p2";
  return "deep";
}

function matchesSource(r: Row, s: Source, brand: string | null): boolean {
  if (s === "all") return true;
  if (s === "tracked") return r.tracked;
  if (s === "brand") return Boolean(brand && r.k.toLowerCase().includes(brand));
  if (s === "gsc") return r.source === "gsc";
  return r.source === "idea";
}

function brandWord(domain: string | undefined): string | null {
  if (!domain) return null;
  const name = domain.toLowerCase().replace(/^www\./, "").split(".")[0];
  return name.length >= 3 ? name : null;
}

export function KeywordsSection({ range, phrase, domain }: { range: number; phrase: string; domain?: string }) {
  const [market, setMarket] = useState<number | null>(null);
  const [text, setText] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [source, setSource] = useState<Source>("all");
  const [band, setBand] = useState<Band>("all");
  const [topic, setTopic] = useState("all");
  const [sort, setSort] = useState<{ key: SortKey; dir: "asc" | "desc" }>({ key: "clicks", dir: "desc" });
  const [seed, setSeed] = useState("");
  const [ideas, setIdeas] = useState<string[]>([]);
  const [found, setFound] = useState<{ seed: string; added: number } | null>(null);
  const [finding, setFinding] = useState(false);
  const [tracking, setTracking] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(text.trim());
      setOffset(0);
    }, 300);
    return () => clearTimeout(t);
  }, [text]);

  const [scope, setScope] = useState(range);
  if (scope !== range) {
    setScope(range);
    setOffset(0);
  }

  const gsc = useApi<QueriesResponse>(
    `/api/v1/site/search-data/queries?days=${range}&limit=${GSC_PAGE}&offset=${offset}${search ? `&search=${encodeURIComponent(search)}` : ""}`,
  );
  const { ai } = usePlan();
  const tracked = useApi<TrackedOverview>(`/api/v1/site/seo/tracked${market ? `?locationCode=${market}` : ""}`);
  const { data: clusters } = usePagedApi<KeywordCluster>("/api/v1/site/seo/clusters?page_size=100");

  const topicOf = useMemo(() => {
    const map = new Map<string, string>();
    for (const c of clusters?.data ?? []) {
      for (const k of [c.mainKeyword, ...c.keywords]) {
        const key = normalizeKeyword(k);
        if (!map.has(key)) map.set(key, c.mainKeyword);
      }
    }
    return map;
  }, [clusters]);

  const difficultyOf = useMemo(
    () => new Map((clusters?.data ?? []).map((c) => [normalizeKeyword(c.mainKeyword), c.difficulty ?? null])),
    [clusters],
  );
  const adsVolumeOf = useMemo(
    () => new Map((clusters?.data ?? []).map((c) => [normalizeKeyword(c.mainKeyword), c.adsVolume || null])),
    [clusters],
  );
  const brand = brandWord(domain);

  const rows = useMemo(() => {
    const trackedBy = new Map((tracked.data?.keywords ?? []).map((t) => [normalizeKeyword(t.keyword), t]));
    const out: Row[] = [];
    const seen = new Set<string>();
    for (const q of gsc.data?.rows ?? []) {
      const key = normalizeKeyword(q.query);
      seen.add(key);
      const t = trackedBy.get(key);
      out.push({
        k: q.query,
        volume: t?.volume ?? null,
        adsVolume: t?.adsVolume ?? adsVolumeOf.get(key) ?? null,
        difficulty: difficultyOf.get(key) ?? null,
        clicks: q.clicks,
        impressions: q.impressions,
        ctr: q.impressions > 0 ? q.clicks / q.impressions : null,
        position: q.position ?? null,
        change:
          q.position != null && q.prevPosition != null ? Math.round((q.prevPosition - q.position) * 10) / 10 : null,
        page: q.page,
        topic: topicOf.get(key) ?? null,
        tracked: Boolean(t),
        source: "gsc",
      });
    }
    const needle = search.toLowerCase();
    for (const t of tracked.data?.keywords ?? []) {
      const key = normalizeKeyword(t.keyword);
      if (seen.has(key) || (needle && !key.includes(needle))) continue;
      seen.add(key);
      out.push({
        k: t.keyword,
        volume: t.volume ?? null,
        adsVolume: t.adsVolume ?? adsVolumeOf.get(key) ?? null,
        difficulty: difficultyOf.get(key) ?? null,
        clicks: null,
        impressions: null,
        ctr: null,
        position: t.position ?? null,
        change: t.change ?? null,
        page: t.url ?? null,
        topic: topicOf.get(key) ?? null,
        tracked: true,
        source: "tracked",
      });
    }
    for (const idea of ideas) {
      const key = normalizeKeyword(idea);
      if (seen.has(key) || (needle && !key.includes(needle))) continue;
      seen.add(key);
      out.push({
        k: idea,
        volume: null,
        adsVolume: adsVolumeOf.get(key) ?? null,
        difficulty: difficultyOf.get(key) ?? null,
        clicks: null,
        impressions: null,
        ctr: null,
        position: null,
        change: null,
        page: null,
        topic: topicOf.get(key) ?? null,
        tracked: false,
        source: "idea",
      });
    }
    return out;
  }, [gsc.data, tracked.data, ideas, topicOf, difficultyOf, adsVolumeOf, search]);

  const topics = useMemo(() => {
    const counts = new Map<string, number>();
    for (const r of rows) if (r.topic) counts.set(r.topic, (counts.get(r.topic) ?? 0) + 1);
    return [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 10).map(([t]) => t);
  }, [rows]);

  const shown = useMemo(() => {
    const big = sort.dir === "asc" ? Infinity : -Infinity;
    const val = (r: Row) => {
      const v = r[sort.key];
      return v === null ? big : v;
    };
    return rows
      .filter(
        (r) =>
          matchesSource(r, source, brand) &&
          (band === "all" || bandOf(r.position) === band) &&
          (topic === "all" || r.topic === topic),
      )
      .sort((a, b) => {
        const x = val(a);
        const y = val(b);
        if (typeof x === "string" && typeof y === "string") return x.localeCompare(y) * (sort.dir === "asc" ? 1 : -1);
        return ((x as number) > (y as number) ? 1 : (x as number) < (y as number) ? -1 : 0) * (sort.dir === "asc" ? 1 : -1);
      });
  }, [rows, source, band, topic, sort, brand]);

  const onSort = (key: SortKey) =>
    setSort((prev) =>
      prev.key === key ? { key, dir: prev.dir === "asc" ? "desc" : "asc" } : { key, dir: ASC_FIRST.has(key) ? "asc" : "desc" },
    );

  const track = async (k: string) => {
    if (!ai) {
      showPaywall();
      return;
    }
    setTracking(k);
    setProblem(null);
    try {
      await api("/api/v1/site/seo/tracked/volumes", { method: "POST", body: { keywords: [k] } });
      await tracked.refresh();
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Could not track this keyword.");
    } finally {
      setTracking(null);
    }
  };

  const untrack = async (k: string) => {
    if (!window.confirm(`Stop tracking "${k}"? Meelu will delete the monthly search numbers it stored for it.`)) return;
    setTracking(k);
    setProblem(null);
    try {
      await api(`/api/v1/site/seo/tracked/${encodeURIComponent(k)}`, { method: "DELETE" });
      await tracked.refresh();
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Could not stop tracking this keyword.");
    } finally {
      setTracking(null);
    }
  };

  const findIdeas = async (e: React.FormEvent) => {
    e.preventDefault();
    const s = seed.trim();
    if (!s) return;
    if (!ai) {
      showPaywall();
      return;
    }
    setFinding(true);
    setProblem(null);
    try {
      const res = await api<{ keywords: string[] }>("/api/v1/site/seo/keyword-ideas", {
        method: "POST",
        body: { seeds: [s], ...(market ? { locationCode: market } : {}) },
      });
      const fresh = res.keywords;
      const known = new Set([...rows.map((r) => normalizeKeyword(r.k)), normalizeKeyword(s)]);
      const added = [...new Set(fresh.map(normalizeKeyword))].filter((k) => k && !known.has(k));
      setIdeas((prev) => [...prev, ...added]);
      setFound({ seed: s, added: added.length });
      setSeed("");
      setSource("idea");
    } catch (err) {
      setProblem(err instanceof Error ? err.message : "Could not find ideas.");
    } finally {
      setFinding(false);
    }
  };

  const exportCsv = () =>
    downloadCsv(
      `keywords-${new Date().toISOString().slice(0, 10)}.csv`,
      ["keyword", "clickstream_searches_per_month", "google_ads_searches_per_month", "difficulty", "clicks", "times_shown", "click_rate", "position", "change", "page", "topic", "tracked", "source"],
      shown.map((r) => [
        r.k,
        r.volume,
        r.adsVolume,
        r.difficulty,
        r.clicks,
        r.impressions,
        r.ctr === null ? null : (r.ctr * 100).toFixed(2),
        r.position === null ? null : r.position.toFixed(1),
        r.change,
        r.page,
        r.topic,
        r.tracked ? "yes" : "no",
        r.source,
      ]),
    );

  const gscTotal = gsc.data?.total ?? 0;
  const trackedCount = tracked.data?.stats.tracked ?? 0;
  const markets = tracked.data?.markets ?? [];

  return (
    <section id="keywords" className="rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-3">
        <h2 className="font-display text-lg font-bold text-ink">
          Keywords{" "}
          <span className="font-sans text-[13px] font-medium text-faint">
            {phrase} · {gscTotal.toLocaleString()} from Search Console · {trackedCount} tracked
          </span>
        </h2>
        <p className="mt-0.5 text-[13px] text-sub">
          This table lists every search you show up for, the searches you track (★) and new ideas. Click ★ to stop
          tracking a search, and sort, filter or download the table as you need.
        </p>
      </div>

      <div className="mb-3 flex flex-wrap items-center gap-2.5">
        <label className="flex min-h-[38px] flex-[1_1_240px] items-center gap-2 rounded-[10px] border border-edge2 px-2.5">
          <SearchIcon size={15} className="text-faint" aria-hidden />
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Filter keywords"
            aria-label="Filter keywords"
            className="min-w-0 flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-faint"
          />
        </label>
        {markets.length > 0 && (
          <label className="flex items-center gap-1.5 text-[13px] text-sub" title="Used for tracked keywords and new ideas">
            Market
            <select
              aria-label="Market"
              value={tracked.data?.locationCode ?? ""}
              onChange={(e) => setMarket(Number(e.target.value))}
              className="min-h-[38px] rounded-[10px] border border-edge2 bg-panel px-2 text-[13px] text-ink"
            >
              {markets.map((m) => (
                <option key={`${m.locationCode}-${m.languageCode}`} value={m.locationCode}>
                  {countryName(m.country)}
                </option>
              ))}
            </select>
          </label>
        )}
        <form onSubmit={findIdeas} className="flex flex-[1_1_320px] gap-2">
          <input
            value={seed}
            onChange={(e) => setSeed(e.target.value)}
            placeholder="Find new keywords, e.g. invoicing for freelancers"
            aria-label="Find new keywords"
            className="min-h-[38px] min-w-0 flex-1 rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink outline-none placeholder:text-faint focus:border-accent"
          />
          <button
            type="submit"
            disabled={finding || !seed.trim()}
            className="inline-flex min-h-[38px] items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
          >
            {finding ? "Looking…" : "Find ideas"}
          </button>
        </form>
      </div>

      {found && (
        <div className="mb-3 rounded-[10px] bg-accent-soft px-3 py-2.5 text-[13px] text-accent-hi">
          {found.added > 0
            ? `Added ${found.added} ideas for "${found.seed}". You can find them under Ideas.`
            : `No new ideas for "${found.seed}" because the table already has them all.`}
        </div>
      )}
      {problem && <p className="mb-3 text-sm text-bad">{problem}</p>}

      <FilterRow label="Show">
        {SOURCES.map(([id, label]) => (
          <FilterChip key={id} active={source === id} onClick={() => setSource(id)}>
            {label} · {rows.filter((r) => matchesSource(r, id, brand)).length}
          </FilterChip>
        ))}
      </FilterRow>
      <FilterRow label="Position">
        {BANDS.map(([id, label]) => (
          <FilterChip key={id} active={band === id} onClick={() => setBand(id)}>
            {label}
          </FilterChip>
        ))}
      </FilterRow>
      {topics.length > 0 && (
        <FilterRow label="Topic">
          <FilterChip active={topic === "all"} onClick={() => setTopic("all")}>
            All topics
          </FilterChip>
          {topics.map((t) => (
            <FilterChip key={t} active={topic === t} onClick={() => setTopic(t)}>
              {t}
            </FilterChip>
          ))}
        </FilterRow>
      )}

      {!gsc.data && gsc.loading ? (
        <Spinner />
      ) : (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[900px] border-collapse text-sm">
            <thead>
              <tr className="border-b border-edge text-xs text-faint">
                <th className="w-9 px-2 py-2.5" />
                {HEADS.map(([key, label, num]) => (
                  <th key={key} className={cn("px-3 py-2.5 font-semibold", num ? "text-right" : "text-left")}>
                    <button type="button" onClick={() => onSort(key)} className="cursor-pointer whitespace-nowrap hover:text-ink">
                      {label}
                      {sort.key === key ? (sort.dir === "asc" ? " ↑" : " ↓") : ""}
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {shown.map((r) => (
                <tr key={`${r.source}:${r.k}`} className="border-b border-panel2">
                  <td className="px-2 py-2.5 text-center">
                    {r.tracked ? (
                      <button
                        type="button"
                        disabled={tracking !== null}
                        onClick={() => void untrack(r.k)}
                        title={`Stop tracking ${r.k}`}
                        aria-label={`Stop tracking ${r.k}`}
                        className="text-lg text-[#f59e0b] hover:text-faint disabled:opacity-50 cursor-pointer"
                      >
                        {tracking === r.k ? "…" : "★"}
                      </button>
                    ) : (
                      <button
                        type="button"
                        disabled={tracking !== null}
                        onClick={() => void track(r.k)}
                        title={`Track ${r.k}`}
                        aria-label={`Track ${r.k}`}
                        className="text-lg text-faint hover:text-[#f59e0b] disabled:opacity-50 cursor-pointer"
                      >
                        {tracking === r.k ? "…" : "☆"}
                      </button>
                    )}
                  </td>
                  <td className="px-3 py-2.5 font-semibold text-ink">{r.k}</td>
                  <td className="px-3 py-2.5 text-right tabular-nums">{r.volume === null ? "—" : r.volume.toLocaleString()}</td>
                  <td
                    className="px-3 py-2.5 text-right tabular-nums text-sub"
                    title="Monthly searches from Google Ads Keyword Planner. Clickstream counts real searches and is usually more accurate."
                  >
                    {r.adsVolume === null ? "—" : r.adsVolume.toLocaleString()}
                  </td>
                  <td
                    className="px-3 py-2.5 text-right tabular-nums"
                    title="How hard it is to reach Google's first page for this search, from 0 (easy) to 100 (very hard)."
                  >
                    {r.difficulty === null ? "—" : r.difficulty}
                  </td>
                  <td className="px-3 py-2.5 text-right tabular-nums">{short(r.clicks)}</td>
                  <td className="px-3 py-2.5 text-right tabular-nums">{short(r.impressions)}</td>
                  <td className="px-3 py-2.5 text-right tabular-nums">
                    {r.ctr === null ? "—" : percent(r.clicks ?? 0, r.impressions ?? 0)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-bold tabular-nums">
                    {r.position === null ? "—" : r.position.toFixed(1)}
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={cn(
                        "font-semibold",
                        !r.change ? "text-faint" : r.change > 0 ? "text-good" : "text-bad",
                      )}
                    >
                      {!r.change ? "—" : r.change > 0 ? `↑ ${r.change}` : `↓ ${Math.abs(r.change)}`}
                    </span>
                  </td>
                  <td className="max-w-56 truncate px-3 py-2.5 text-sub" title={r.page ?? undefined}>
                    {r.page ? shortPath(r.page) : "—"}
                  </td>
                  <td className="px-3 py-2.5">
                    {r.topic ? (
                      <span className="rounded-full bg-panel2 px-2.5 py-0.5 text-xs font-semibold text-[#334155]">{r.topic}</span>
                    ) : (
                      <span className="text-faint">—</span>
                    )}
                  </td>
                </tr>
              ))}
              {shown.length === 0 && (
                <tr>
                  <td colSpan={12} className="px-3 py-8 text-center text-sub">
                    No keyword matches these filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[13px] text-faint">
        <span>
          {shown.length.toLocaleString()} shown
          {gscTotal > GSC_PAGE &&
            ` · Search Console searches ${offset + 1}–${Math.min(offset + GSC_PAGE, gscTotal)} of ${gscTotal.toLocaleString()}, by clicks`}
        </span>
        <span className="flex gap-2">
          <SmallButton onClick={exportCsv} disabled={shown.length === 0}>
            <Download size={14} aria-hidden /> Download CSV
          </SmallButton>
          {gscTotal > GSC_PAGE && (
            <>
              <SmallButton disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - GSC_PAGE))}>
                Previous
              </SmallButton>
              <SmallButton disabled={offset + GSC_PAGE >= gscTotal} onClick={() => setOffset(offset + GSC_PAGE)}>
                Next
              </SmallButton>
            </>
          )}
        </span>
      </div>
    </section>
  );
}

function FilterRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div role="group" aria-label={label} className="mb-2 flex flex-wrap items-center gap-2">
      <span className="w-14 text-xs font-bold text-faint">{label}</span>
      {children}
    </div>
  );
}

export function SmallButton({
  children,
  onClick,
  disabled,
}: {
  children: React.ReactNode;
  onClick: () => void;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="inline-flex min-h-[34px] items-center gap-1.5 rounded-[10px] border border-edge2 bg-panel px-3 text-[13px] font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
    >
      {children}
    </button>
  );
}
