"use client";

import { useEffect, useState } from "react";
import { Search as SearchIcon } from "lucide-react";
import { FilterChip } from "@/components/page";
import { Spinner } from "@/components/ui";
import { api, useApi } from "@/lib/use-api";
import { cn, formatDate } from "@/lib/utils";
import { SmallButton } from "./keywords";
import { MAX_COMPARE_PAGES, SELECTED_COLORS, percent, short, shortPath, stripSlash } from "./shared";

interface PageRow {
  page: string;
  clicks: number;
  impressions: number;
  position: number | null;
  indexState: string | null;
  coverageState: string | null;
  googleCanonical: string | null;
  lastCrawlTime: string | null;
  indexCheckedAt: string | null;
}

type SortKey = "page" | "clicks" | "impressions" | "ctr" | "position" | "index" | "crawled" | "inspected";

const PAGE_SIZE = 20;

const INDEX: Record<string, { label: string; color: string; style: string }> = {
  indexed: { label: "Indexed", color: "#10b981", style: "bg-[#ecfdf5] text-good" },
  "crawled-not-indexed": { label: "Read, not in Google", color: "#f59e0b", style: "bg-[#fffbeb] text-warn" },
  discovered: { label: "Found, not read yet", color: "#94a3b8", style: "bg-panel2 text-sub" },
  excluded: { label: "Left out", color: "#cbd5e1", style: "bg-panel2 text-sub" },
  blocked: { label: "Blocked", color: "#ef4444", style: "bg-[#fef2f2] text-bad" },
  "unknown-to-google": { label: "Not known to Google", color: "#64748b", style: "bg-panel2 text-[#334155]" },
  unknown: { label: "Unknown", color: "#64748b", style: "bg-panel2 text-[#334155]" },
  unchecked: { label: "Not checked yet", color: "#e2e8f0", style: "bg-panel2 text-faint" },
};

const HEADS: [SortKey, string, boolean][] = [
  ["page", "Page", false],
  ["clicks", "Clicks", true],
  ["impressions", "Shown", true],
  ["ctr", "Click rate", true],
  ["position", "Position", true],
  ["index", "In Google", false],
  ["crawled", "Last read by Google", false],
  ["inspected", "Status checked", false],
];

const ASC_FIRST = new Set<SortKey>(["page", "position", "index", "crawled", "inspected"]);

export function PagesSection({
  range,
  phrase,
  selected,
  onToggle,
  canInspect,
  indexation,
}: {
  range: number;
  phrase: string;
  selected: string[];
  onToggle: (url: string) => void;
  canInspect: boolean;
  indexation: Record<string, number> | undefined;
}) {
  const [sort, setSort] = useState<{ key: SortKey; dir: "asc" | "desc" }>({ key: "clicks", dir: "desc" });
  const [offset, setOffset] = useState(0);
  const [text, setText] = useState("");
  const [search, setSearch] = useState("");
  const [band, setBand] = useState<string | null>(null);
  const [checking, setChecking] = useState<string | null>(null);
  const [checked, setChecked] = useState<Record<string, true>>({});
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(text.trim());
      setOffset(0);
    }, 300);
    return () => clearTimeout(t);
  }, [text]);

  const { data, refresh } = useApi<{ rows: PageRow[]; total: number }>(
    `/api/v1/site/search-data/pages?days=${range}&sort=${sort.key}&dir=${sort.dir}&limit=${PAGE_SIZE}&offset=${offset}${search ? `&search=${encodeURIComponent(search)}` : ""}`,
  );

  const onSort = (key: SortKey) => {
    setSort((prev) =>
      prev.key === key ? { key, dir: prev.dir === "asc" ? "desc" : "asc" } : { key, dir: ASC_FIRST.has(key) ? "asc" : "desc" },
    );
    setOffset(0);
  };

  const recheck = async (url: string) => {
    setChecking(url);
    setProblem(null);
    try {
      await api("/api/v1/site/google/search-console/inspect", { method: "POST", body: { url } });
      setChecked((prev) => ({ ...prev, [url]: true }));
      await refresh();
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Google could not check this page right now.");
    } finally {
      setChecking(null);
    }
  };

  const slot = (url: string) => selected.findIndex((s) => stripSlash(s) === stripSlash(url));
  const rows = (data?.rows ?? []).filter((r) => !band || (r.indexState ?? "unchecked") === band);
  const bands = Object.entries(indexation ?? {}).filter(([, n]) => n > 0);

  return (
    <section id="pages" className="rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-bold text-ink">
            Your pages on Google <span className="font-sans text-[13px] font-medium text-faint">{phrase}</span>
          </h2>
          <p className="mt-0.5 text-[13px] text-sub">
            Tick up to {MAX_COMPARE_PAGES} pages to compare them on the chart above.
            {band ? ` Showing: ${INDEX[band]?.label ?? band}.` : ""}
          </p>
        </div>
        <label className="flex min-h-[38px] flex-[0_1_280px] items-center gap-2 rounded-[10px] border border-edge2 px-2.5">
          <SearchIcon size={15} className="text-faint" aria-hidden />
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Filter pages"
            aria-label="Filter pages"
            className="min-w-0 flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-faint"
          />
        </label>
      </div>

      {bands.length > 0 && (
        <div role="group" aria-label="Filter by Google status" className="mb-3 flex flex-wrap gap-2">
          {bands.map(([key, n]) => (
            <FilterChip
              key={key}
              active={band === key}
              color={INDEX[key]?.color}
              onClick={() => setBand(band === key ? null : key)}
            >
              {INDEX[key]?.label ?? key} · {n}
            </FilterChip>
          ))}
        </div>
      )}

      {problem && <p className="mb-2 text-sm text-bad">{problem}</p>}
      {!data ? (
        <Spinner />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[900px] border-collapse text-sm">
            <thead>
              <tr className="border-b border-edge text-xs text-faint">
                <th className="w-8 px-2 py-2.5" />
                {HEADS.map(([key, label, num]) => (
                  <th key={key} className={cn("px-3 py-2.5 font-semibold", num ? "text-right" : "text-left")}>
                    <button type="button" onClick={() => onSort(key)} className="cursor-pointer whitespace-nowrap hover:text-ink">
                      {label}
                      {sort.key === key ? (sort.dir === "asc" ? " ↑" : " ↓") : ""}
                    </button>
                  </th>
                ))}
                {canInspect && <th className="px-2 py-2.5" />}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const at = slot(r.page);
                const idx = INDEX[r.indexState ?? "unchecked"] ?? INDEX.unknown;
                const differs = !!r.googleCanonical && stripSlash(r.googleCanonical) !== stripSlash(r.page);
                return (
                  <tr key={r.page} className={cn("border-b border-panel2", at >= 0 && "bg-accent-soft/50")}>
                    <td className="px-2 py-2.5">
                      <input
                        type="checkbox"
                        checked={at >= 0}
                        disabled={at < 0 && selected.length >= MAX_COMPARE_PAGES}
                        onChange={() => onToggle(r.page)}
                        aria-label={`Compare ${shortPath(r.page)}`}
                        className="h-[18px] w-[18px] cursor-pointer accent-accent"
                      />
                    </td>
                    <td
                      className="max-w-72 truncate px-3 py-2.5 font-semibold text-ink"
                      title={r.page}
                      style={at >= 0 ? { boxShadow: `inset 3px 0 0 ${SELECTED_COLORS[at]}` } : undefined}
                    >
                      {shortPath(r.page)}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{short(r.clicks)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{short(r.impressions)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{percent(r.clicks, r.impressions)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums">{r.position == null ? "—" : r.position.toFixed(1)}</td>
                    <td className="px-3 py-2.5" title={r.coverageState ?? undefined}>
                      <span className={cn("rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap", idx.style)}>
                        {idx.label}
                      </span>
                      {differs && (
                        <span
                          className="ml-1.5 cursor-help text-xs font-semibold text-bad"
                          title={`Google picked a different address for this page: ${r.googleCanonical}`}
                        >
                          other address
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap text-sub">{r.lastCrawlTime ? formatDate(r.lastCrawlTime) : "Never"}</td>
                    <td className="px-3 py-2.5 whitespace-nowrap text-sub">
                      {checked[r.page] ? "Just now" : r.indexCheckedAt ? formatDate(r.indexCheckedAt) : "Never"}
                    </td>
                    {canInspect && (
                      <td className="px-2 py-2.5">
                        <button
                          type="button"
                          disabled={checking !== null}
                          onClick={() => void recheck(r.page)}
                          aria-label={`Ask Google to re-check ${shortPath(r.page)}`}
                          className="min-h-8 rounded-lg px-2 text-[13px] font-semibold text-accent-hi hover:bg-accent-soft disabled:opacity-50 cursor-pointer"
                        >
                          {checking === r.page ? "Checking…" : "Re-check"}
                        </button>
                      </td>
                    )}
                  </tr>
                );
              })}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={10} className="px-3 py-8 text-center text-sub">
                    No page matches.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
      {data && (
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[13px] text-faint">
          <span>
            {data.total === 0
              ? "Nothing to show."
              : `${offset + 1}–${offset + data.rows.length} of ${data.total.toLocaleString()} pages`}
          </span>
          <span className="flex gap-1.5">
            <SmallButton disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
              Previous
            </SmallButton>
            <SmallButton disabled={offset + data.rows.length >= data.total} onClick={() => setOffset(offset + PAGE_SIZE)}>
              Next
            </SmallButton>
          </span>
        </div>
      )}
    </section>
  );
}
