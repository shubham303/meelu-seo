"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { FilterChip, Page, useAskMeelu } from "@/components/page";
import { Spinner } from "@/components/ui";
import { plainChips } from "@/features/prompt-chips/lib";
import { api, useApi, useCurrentSite } from "@/lib/use-api";
import { cn, formatRelative } from "@/lib/utils";
import { normalizeKeyword, shortPath, type Competitor, type TrackedOverview } from "../search/shared";
import {
  MAX_COMPARE_KEYWORDS,
  normalizeDomain,
  oursOf,
  positionOf,
  runComparison,
  useComparison,
  type Comparison,
} from "./compare";

interface LinkTarget {
  domain: string;
  backlinks: number;
  fetchedAt: string;
}

type View = "gap" | "behind" | "ahead";

const VIEWS: [View, string][] = [
  ["gap", "They rank, you don't"],
  ["behind", "They're ahead"],
  ["ahead", "You're ahead"],
];

const ASK_CHIPS = plainChips([
  "Who are my real competitors on Google?",
  "Where are my competitors beating me?",
  "Which competitor searches should I go after?",
]);

interface CompareRow {
  keyword: string;
  volume: number | null;
  them: number | null;
  you: number | null;
  theirPage: string | null;
  view: View | null;
}

function rowsFor(comparison: Comparison, domain: string, tracked: TrackedOverview | null): CompareRow[] {
  const byKeyword = new Map((tracked?.keywords ?? []).map((t) => [normalizeKeyword(t.keyword), t]));
  return comparison.keywords.map((k) => {
    const results = comparison.results[k];
    const theirs = positionOf(results, domain);
    const ours = oursOf(results);
    const t = byKeyword.get(normalizeKeyword(k));
    const you = ours?.position ?? (t?.position ? Math.round(t.position) : null);
    const them = theirs?.position ?? null;
    let view: View | null = null;
    if (them !== null && you === null) view = "gap";
    else if (them !== null && you !== null) view = them < you ? "behind" : "ahead";
    else if (them === null && you !== null && ours) view = "ahead";
    return { keyword: k, volume: t?.volume ?? null, them, you, theirPage: theirs?.url ?? null, view };
  });
}

export default function CompetitorsPage() {
  const site = useCurrentSite();
  const ask = useAskMeelu();
  const { data: competitors, loading, error, refresh } = useApi<Competitor[]>("/api/v1/site/seo/competitors");
  const { data: targets, refresh: refreshTargets } = useApi<LinkTarget[]>("/api/v1/site/backlinks/targets");
  const { data: tracked } = useApi<TrackedOverview>("/api/v1/site/seo/tracked");
  const { comparison, running, done, total } = useComparison();
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [view, setView] = useState<View>("gap");

  const list = useMemo(() => competitors ?? [], [competitors]);
  const current = list.find((c) => c.domain === picked) ?? list[0] ?? null;
  const links = new Map((targets ?? []).map((t) => [t.domain, t]));
  const trackedKeywords = (tracked?.keywords ?? []).map((k) => k.keyword);

  const perCompetitor = useMemo(() => {
    const out = new Map<string, CompareRow[]>();
    if (!comparison) return out;
    for (const c of list) out.set(c.domain, rowsFor(comparison, c.domain, tracked));
    return out;
  }, [comparison, list, tracked]);

  const suggested = useMemo(() => {
    if (!comparison) return [];
    const saved = new Set(list.map((c) => normalizeDomain(c.domain)));
    const counts = new Map<string, number>();
    for (const k of comparison.keywords) {
      const seen = new Set<string>();
      for (const r of comparison.results[k] ?? []) {
        const d = normalizeDomain(r.domain);
        if (r.ours || saved.has(d) || seen.has(d)) continue;
        seen.add(d);
        counts.set(d, (counts.get(d) ?? 0) + 1);
      }
    }
    return [...counts.entries()].filter(([, n]) => n >= 2).sort((a, b) => b[1] - a[1]).slice(0, 5);
  }, [comparison, list]);

  const run = async (key: string, work: () => Promise<unknown>) => {
    setBusy(key);
    setProblem(null);
    try {
      await work();
      await refresh();
      void refreshTargets();
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(null);
    }
  };

  const add = (domains: string[]) =>
    run("add", async () => {
      await api("/api/v1/site/seo/competitors", { method: "POST", body: { domains } });
      setDraft("");
    });

  const toAdd = draft
    .split(/[\s,]+/)
    .map((d) => d.trim())
    .filter(Boolean);

  const rows = useMemo(
    () => (current ? (perCompetitor.get(current.domain) ?? []) : []),
    [current, perCompetitor],
  );
  const topPages = useMemo(() => {
    const pages = new Map<string, { url: string; searches: number; best: number }>();
    for (const r of rows) {
      if (!r.theirPage || r.them === null) continue;
      const p = pages.get(r.theirPage) ?? { url: r.theirPage, searches: 0, best: r.them };
      p.searches += 1;
      p.best = Math.min(p.best, r.them);
      pages.set(r.theirPage, p);
    }
    return [...pages.values()].sort((a, b) => b.searches - a.searches || a.best - b.best).slice(0, 6);
  }, [rows]);

  return (
    <PageEnter>
      <Page
        title="Competitors"
        subtitle="The sites you compete with on Google: where they show up, where they beat you, and which of their pages do it."
        askAction="ask-seo"
        askTitle="Ask Meelu — Competitors"
        askChips={ASK_CHIPS}
        askHint="Ask who you compete with, or how you compare with one of them."
        wide
      >
        <section className="rounded-2xl border border-edge bg-panel p-[18px]">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-display text-lg font-bold text-ink">Your competitors</h2>
            <form
              className="flex flex-[0_1_380px] gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                if (toAdd.length) void add(toAdd);
              }}
            >
              <input
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder="Add a competitor, e.g. rival.com"
                aria-label="Add a competitor"
                className="min-h-[38px] min-w-0 flex-1 rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink outline-none placeholder:text-faint focus:border-accent"
              />
              <button
                type="submit"
                disabled={!toAdd.length || busy !== null}
                className="inline-flex min-h-[38px] items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
              >
                {busy === "add" ? "Adding…" : "Add"}
              </button>
            </form>
          </div>
          {problem && <p className="mb-2 text-sm text-bad">{problem}</p>}
          {error && <p className="mb-2 text-sm text-bad">{error}</p>}
          {loading && !competitors ? (
            <Spinner />
          ) : list.length === 0 ? (
            <p className="py-6 text-center text-sub">
              No competitors saved yet. Add the sites you lose customers to, or ask Meelu who shows up next to you on
              Google.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] border-collapse text-sm">
                <thead>
                  <tr className="border-b border-edge text-left text-xs text-faint">
                    <th className="px-3 py-2.5 font-semibold">Site</th>
                    <th className="px-3 py-2.5 text-right font-semibold" title="A score for how strong the whole site is on Google. Higher is stronger.">
                      Site strength
                    </th>
                    <th className="px-3 py-2.5 text-right font-semibold">On page 1 for your searches</th>
                    <th className="px-3 py-2.5 text-right font-semibold">They beat you on</th>
                    <th className="px-3 py-2.5 text-right font-semibold">Links to them found</th>
                    <th className="px-3 py-2.5" />
                  </tr>
                </thead>
                <tbody>
                  {list.map((c) => {
                    const r = perCompetitor.get(c.domain);
                    const onPage = r ? r.filter((x) => x.them !== null).length : null;
                    const beat = r ? r.filter((x) => x.view === "gap" || x.view === "behind").length : null;
                    const fetched = links.get(c.domain);
                    const active = current?.id === c.id;
                    return (
                      <tr
                        key={c.id}
                        onClick={() => setPicked(c.domain)}
                        className={cn(
                          "cursor-pointer border-b border-panel2 transition-colors",
                          active ? "bg-accent-soft/60" : "hover:bg-panel2",
                        )}
                      >
                        <td className="px-3 py-3">
                          <div className="font-semibold text-ink">{c.domain}</div>
                          <div className="text-xs text-faint">Added {formatRelative(c.createdAt)}</div>
                        </td>
                        <td className="px-3 py-3 text-right tabular-nums">{c.domainRank ?? "—"}</td>
                        <td className="px-3 py-3 text-right tabular-nums">{onPage === null ? "—" : `${onPage} of ${r?.length}`}</td>
                        <td className="px-3 py-3 text-right tabular-nums">
                          {beat === null ? "—" : <b className={beat > 0 ? "text-bad" : "text-ink"}>{beat}</b>}
                        </td>
                        <td className="px-3 py-3 text-right tabular-nums text-sub">
                          {fetched ? (
                            <span title={`Fetched ${formatRelative(fetched.fetchedAt)}`}>{fetched.backlinks.toLocaleString()}</span>
                          ) : (
                            "not fetched"
                          )}
                        </td>
                        <td className="px-3 py-3" onClick={(e) => e.stopPropagation()}>
                          <span className="flex items-center justify-end gap-1">
                            <a
                              href={`https://${c.domain}`}
                              target="_blank"
                              rel="noreferrer"
                              aria-label={`Open ${c.domain}`}
                              className="rounded-lg p-1.5 text-faint hover:bg-panel2 hover:text-ink"
                            >
                              <ExternalLink size={14} />
                            </a>
                            <button
                              type="button"
                              disabled={busy !== null}
                              title="Look up the sites that link to them. Uses credits. The Backlinks page uses this to find sites that could link to you."
                              onClick={() =>
                                void run(`fetch:${c.id}`, () =>
                                  api("/api/v1/site/backlinks/fetch", { method: "POST", body: { domains: [c.domain] } }),
                                )
                              }
                              className="min-h-[30px] rounded-lg px-2 text-xs font-semibold text-accent-hi hover:bg-accent-soft disabled:opacity-50 cursor-pointer"
                            >
                              {busy === `fetch:${c.id}` ? "Looking…" : fetched ? "Refresh links" : "Find their links"}
                            </button>
                            <button
                              type="button"
                              disabled={busy !== null}
                              aria-label={`Remove ${c.domain}`}
                              onClick={() =>
                                void run(c.id, async () => {
                                  await api(`/api/v1/site/seo/competitors/${c.id}`, { method: "DELETE" });
                                  if (fetched) {
                                    await api(`/api/v1/site/backlinks/domains/${encodeURIComponent(c.domain)}`, {
                                      method: "DELETE",
                                    });
                                  }
                                })
                              }
                              className="min-h-[30px] rounded-lg px-2 text-xs font-semibold text-sub hover:bg-panel2 disabled:opacity-50 cursor-pointer"
                            >
                              Remove
                            </button>
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
          {suggested.length > 0 && (
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold text-faint">Meelu sees these on page 1 next to you often:</span>
              {suggested.map(([d, n]) => (
                <FilterChip key={d} active={false} onClick={() => void add([d])}>
                  + {d} <span className="font-normal text-faint">· {n} of your searches</span>
                </FilterChip>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-edge bg-panel p-[18px]">
          <div className="mb-1 flex flex-wrap items-baseline justify-between gap-3">
            <h2 className="font-display text-lg font-bold text-ink">You vs {current?.domain ?? "a competitor"}</h2>
            {comparison && (
              <span className="text-[13px] text-faint">
                Checked {formatRelative(comparison.checkedAt)} · {comparison.keywords.length} tracked searches compared
              </span>
            )}
          </div>
          {trackedKeywords.length === 0 ? (
            <p className="text-sub">
              Meelu compares you on the searches you track. Star a few searches in the{" "}
              <Link href="/dashboard/search#keywords">Keywords table on Search</Link> first.
            </p>
          ) : (
            <div className="mb-3 flex flex-wrap items-center gap-3">
              <p className="flex-1 text-[13px] text-sub">
                Meelu looks at Google&apos;s first page for {Math.min(trackedKeywords.length, MAX_COMPARE_KEYWORDS)} of your
                tracked searches and sees who shows up. Each check uses a little credit; results are reused for a week.
              </p>
              <button
                type="button"
                disabled={running || !site || list.length === 0}
                onClick={() => site && void runComparison(site, trackedKeywords, tracked?.locationCode)}
                className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-50 cursor-pointer"
              >
                {running ? `Checking ${done} of ${total}…` : comparison ? "Check again" : "Compare now"}
              </button>
            </div>
          )}
          {comparison && current && (
            <>
              {comparison.failed.length > 0 && (
                <p className="mb-2 text-[13px] text-warn">
                  Could not check {comparison.failed.length} search{comparison.failed.length === 1 ? "" : "es"}:{" "}
                  {comparison.failed.join(", ")}.
                </p>
              )}
              <div className="mb-2.5 flex flex-wrap gap-2">
                {VIEWS.map(([id, label]) => (
                  <FilterChip key={id} active={view === id} onClick={() => setView(id)}>
                    {label} · {rows.filter((r) => r.view === id).length}
                  </FilterChip>
                ))}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[640px] border-collapse text-sm">
                  <thead>
                    <tr className="border-b border-edge text-left text-xs text-faint">
                      <th className="px-3 py-2.5 font-semibold">Search</th>
                      <th className="px-3 py-2.5 text-right font-semibold">Searches / mo</th>
                      <th className="px-3 py-2.5 text-right font-semibold">{current.domain}</th>
                      <th className="px-3 py-2.5 text-right font-semibold">You</th>
                      <th className="px-3 py-2.5 font-semibold">Their page</th>
                      <th className="px-3 py-2.5" />
                    </tr>
                  </thead>
                  <tbody>
                    {rows
                      .filter((r) => r.view === view)
                      .map((r) => (
                        <tr key={r.keyword} className="border-b border-panel2">
                          <td className="px-3 py-2.5 font-semibold text-ink">{r.keyword}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums">{r.volume?.toLocaleString() ?? "—"}</td>
                          <td className="px-3 py-2.5 text-right font-bold tabular-nums">{r.them === null ? "—" : `#${r.them}`}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums">{r.you === null ? "—" : `#${r.you}`}</td>
                          <td className="max-w-64 truncate px-3 py-2.5 text-sub" title={r.theirPage ?? undefined}>
                            {r.theirPage ? shortPath(r.theirPage) : "—"}
                          </td>
                          <td className="px-3 py-2.5 text-right">
                            {view !== "ahead" && (
                              <button
                                type="button"
                                onClick={() =>
                                  ask({
                                    askAction: "ask-seo",
                                    askTitle: `Ask Meelu — ${r.keyword}`,
                                    taskKey: `beat:${current.domain}:${r.keyword}`,
                                    autoStart: `${current.domain} ranks #${r.them} for "${r.keyword}"${r.theirPage ? ` with ${r.theirPage}` : ""}, and I ${r.you === null ? "am not on page 1" : `rank #${r.you}`}. Compare their page with mine and tell me in plain words what they do better and what I could change.`,
                                  })
                                }
                                className="text-xs font-semibold text-accent-hi hover:underline cursor-pointer"
                              >
                                Ask Meelu why
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    {rows.filter((r) => r.view === view).length === 0 && (
                      <tr>
                        <td colSpan={6} className="px-3 py-6 text-center text-sub">
                          Nothing here.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </section>

        {comparison && current && topPages.length > 0 && (
          <section className="rounded-2xl border border-edge bg-panel p-[18px]">
            <h2 className="mb-1 font-display text-lg font-bold text-ink">Their pages on your searches</h2>
            <p className="mb-2.5 text-[13px] text-sub">
              The pages of {current.domain} that show up on Google&apos;s first page for your tracked searches.
            </p>
            {topPages.map((p) => (
              <div key={p.url} className="flex flex-wrap justify-between gap-2.5 border-t border-panel2 py-2 text-[13px]">
                <a href={p.url} target="_blank" rel="noreferrer" className="font-semibold text-ink hover:text-accent-hi">
                  {shortPath(p.url)}
                </a>
                <span className="text-sub">
                  {p.searches} search{p.searches === 1 ? "" : "es"} · best #{p.best}
                </span>
              </div>
            ))}
          </section>
        )}
      </Page>
    </PageEnter>
  );
}
