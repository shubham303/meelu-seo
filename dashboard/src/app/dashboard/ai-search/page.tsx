"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Page, useAskMeelu } from "@/components/page";
import { PlainButton } from "@/components/view-tiles";
import { ConfirmDelete, Spinner } from "@/components/ui";
import { api, useApi } from "@/lib/use-api";
import type { GeoAiAnswer, GeoPlatform, GeoQuery, GeoSummary, SiteProfile } from "@/lib/types";
import { cn, formatRelative } from "@/lib/utils";
import { plainChips } from "@/features/prompt-chips/lib";
import { PLATFORM, finishedCheck, isRunning } from "./lib";
import { isNoCredits } from "@/features/plan/plan-api";
import { UpgradeLink } from "@/features/plan/limits";
import { SuggestedQuestions } from "./suggested-questions";

const POLL_MS = 3000;
const ENGINES: GeoPlatform[] = ["chat_gpt", "claude", "ai_overview"];
const STARTERS = plainChips([
  "Why do AI tools not mention me?",
  "Which of my pages should AI tools cite?",
  "What would raise how often I am mentioned?",
]);

type Mark = "cite" | "name" | "none" | "pending" | "error";

const MARK: Record<Mark, { sym: string; className: string; label: string }> = {
  cite: { sym: "↗", className: "bg-[#ecfdf5] text-good", label: "links to you" },
  name: { sym: "✓", className: "bg-accent-soft text-accent-hi", label: "names you" },
  none: { sym: "–", className: "bg-panel2 text-faint", label: "not mentioned" },
  pending: { sym: "…", className: "text-faint", label: "not asked yet" },
  error: { sym: "!", className: "bg-[#fffbeb] text-warn", label: "could not ask" },
};

function brandTerms(site: SiteProfile | null): string[] {
  if (!site) return [];
  const root = site.domain.replace(/^www\./, "").split(".")[0];
  return Array.from(new Set([site.name, site.domain, root].map((t) => t?.trim().toLowerCase()).filter((t): t is string => Boolean(t && t.length > 2))));
}

function markOf(answer: GeoAiAnswer | undefined, terms: string[]): Mark {
  if (!answer) return "pending";
  if (answer.error) return "error";
  if (!answer.shown) return "none";
  if (answer.citedUs) return "cite";
  const text = answer.text.toLowerCase();
  return terms.some((t) => text.includes(t)) ? "name" : "none";
}

export default function AiSearchPage() {
  const ask = useAskMeelu();
  const { data: queries, loading, error: loadError, refresh: refreshQueries } = useApi<GeoQuery[]>("/api/v1/geo/queries");
  const { data: summary, refresh: refreshSummary } = useApi<GeoSummary>("/api/v1/geo/summary");
  const { data: site } = useApi<SiteProfile>("/api/v1/site");
  const [draft, setDraft] = useState("");
  const [saving, setSaving] = useState(false);
  const [checking, setChecking] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [engine, setEngine] = useState<GeoPlatform | null>(null);
  const [removing, setRemoving] = useState<GeoQuery | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [noCredits, setNoCredits] = useState(false);
  const terms = useMemo(() => brandTerms(site), [site]);

  const refreshAll = useCallback(async () => {
    await Promise.all([refreshQueries(), refreshSummary()]);
  }, [refreshQueries, refreshSummary]);

  const rows = useMemo(() => queries ?? [], [queries]);
  const anyRunning = rows.some(isRunning);

  useEffect(() => {
    if (!anyRunning) return;
    const timer = window.setInterval(() => void refreshAll(), POLL_MS);
    return () => window.clearInterval(timer);
  }, [anyRunning, refreshAll]);

  const marks = useMemo(
    () =>
      new Map(
        rows.map((q) => {
          const check = finishedCheck(q);
          return [
            q.id,
            Object.fromEntries(
              ENGINES.map((e) => [e, check ? markOf(check.aiAnswers.find((a) => a.platform === e), terms) : "pending"]),
            ) as Record<GeoPlatform, Mark>,
          ];
        }),
      ),
    [rows, terms],
  );

  const perEngine = ENGINES.map((e) => {
    let asked = 0;
    let mentioned = 0;
    for (const q of rows) {
      const m = marks.get(q.id)?.[e];
      if (m === "cite" || m === "name" || m === "none") asked += 1;
      if (m === "cite" || m === "name") mentioned += 1;
    }
    return { engine: e, asked, mentioned, rate: asked ? Math.round((mentioned / asked) * 100) : null };
  });
  const askedAll = perEngine.reduce((a, b) => a + b.asked, 0);
  const mentionedAll = perEngine.reduce((a, b) => a + b.mentioned, 0);
  const checkedQuestions = rows.filter((q) => finishedCheck(q)).length;

  const addQuestions = async (texts: string[]) => {
    const clean = texts.map((t) => t.trim()).filter(Boolean);
    if (clean.length === 0) return;
    setSaving(true);
    setError(null);
    setNoCredits(false);
    try {
      await api("/api/v1/geo/queries", { method: "POST", body: clean.map((text) => ({ text })) });
      setDraft("");
      await refreshAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The question did not save.");
      setNoCredits(isNoCredits(e));
    } finally {
      setSaving(false);
    }
  };

  const startChecks = async () => {
    setChecking(true);
    setError(null);
    setNoCredits(false);
    try {
      const res = await api<{ started: unknown[]; alreadyRunning: number }>("/api/v1/geo/checks", {
        method: "POST",
        body: {},
      });
      if (res.started.length === 0 && res.alreadyRunning === 0) {
        setError("Every question has already been asked in the last 7 days.");
      }
      await refreshAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The check did not start.");
      setNoCredits(isNoCredits(e));
    } finally {
      setChecking(false);
    }
  };

  const stopChecks = async () => {
    setError(null);
    setNoCredits(false);
    try {
      await api("/api/v1/geo/checks/stop", { method: "POST", body: {} });
      await refreshAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The checks did not stop.");
    }
  };

  const stopTracking = async (q: GeoQuery) => {
    setError(null);
    setNoCredits(false);
    try {
      await api(`/api/v1/geo/queries/${q.id}`, { method: "DELETE" });
      setSelected(null);
      await refreshAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The question was not removed.");
    } finally {
      setRemoving(null);
    }
  };

  const suggest = () =>
    ask({
      askAction: "geo-setup",
      askTitle: "Suggest questions to track",
      askHint: "Meelu suggests questions your buyers ask, based on your site and Search Console, and tracks each one only after you approve it.",
      autoStart: "Suggest questions this website should track in AI search. Show me the list first; add only the ones I approve.",
      taskKey: "ai-search:suggest",
    });

  const current = rows.find((q) => q.id === selected) ?? rows[0] ?? null;

  return (
    <PageEnter>
      <Page
        title="AI search"
        subtitle="Do ChatGPT, Claude and Google's AI answers recommend you? Meelu asks them your buyers' questions and shows you what they say."
        askAction="ask-geo"
        askTitle="Ask Meelu — AI search"
        askChips={STARTERS}
        askHint="Ask why an AI tool does not mention you, which page it should cite, or what you should change."
        actions={
          anyRunning ? (
            <PlainButton onClick={() => void stopChecks()}>Stop asking</PlainButton>
          ) : (
            <PlainButton disabled={checking || rows.length === 0} onClick={() => void startChecks()}>
              {checking ? "Starting…" : "Ask again now"}
            </PlainButton>
          )
        }
      >
        {loading && !queries ? (
          <Spinner />
        ) : !queries ? (
          <p className="text-sm text-bad">{loadError ?? "The questions did not load."}</p>
        ) : (
          <>
            <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
              <section className="rounded-2xl border border-edge bg-panel p-5">
                <div className="text-[13px] font-semibold text-sub">Answers that mention you</div>
                <div className="mt-1 font-display text-[40px] font-bold leading-tight text-ink">
                  {askedAll ? `${Math.round((mentionedAll / askedAll) * 100)}%` : "—"}
                </div>
                <p className="mt-1 text-[13px] text-faint">
                  {askedAll
                    ? `${mentionedAll} of ${askedAll} answers (${checkedQuestions} question${checkedQuestions === 1 ? "" : "s"} × ${ENGINES.length} AI tools).`
                    : "There are no answers yet. Add a question below and Meelu will ask each AI tool."}
                </p>
                {summary?.lastCheckedAt && (
                  <p className="mt-2 text-xs text-faint">Last asked {formatRelative(summary.lastCheckedAt)}</p>
                )}
              </section>
              <section className="rounded-2xl border border-edge bg-panel p-5">
                <h2 className="mb-3 font-display text-lg font-bold text-ink">Answers that mention you, by AI tool</h2>
                <div className="flex flex-col gap-3">
                  {perEngine.map((e) => (
                    <div key={e.engine} className="grid grid-cols-[130px_minmax(0,1fr)_56px] items-center gap-3 text-[13.5px]">
                      <span className="font-semibold text-ink">{PLATFORM[e.engine]}</span>
                      <div className="h-2.5 overflow-hidden rounded-full bg-panel2">
                        <div className="h-full rounded-full bg-accent" style={{ width: `${e.rate ?? 0}%` }} />
                      </div>
                      <span className="text-right tabular-nums text-sub">{e.rate === null ? "—" : `${e.rate}%`}</span>
                    </div>
                  ))}
                </div>
              </section>
            </div>

            <SuggestedQuestions onTracked={refreshAll} />

            <div className="grid gap-4 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
              <section className="flex min-w-0 flex-col gap-3 rounded-2xl border border-edge bg-panel p-5">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h2 className="font-display text-lg font-bold text-ink">
                    The questions Meelu asks{" "}
                    <span className="text-[13px] font-normal text-faint">
                      {rows.length} tracked
                      {summary?.running ? ` · ${summary.running} being asked now` : ""}
                    </span>
                  </h2>
                  <span className="flex flex-wrap gap-3 text-xs text-faint">
                    {(["cite", "name", "none"] as Mark[]).map((m) => (
                      <span key={m} className="inline-flex items-center gap-1">
                        <span className={cn("inline-flex h-5 w-5 items-center justify-center rounded-md text-xs font-bold", MARK[m].className)}>
                          {MARK[m].sym}
                        </span>
                        {MARK[m].label}
                      </span>
                    ))}
                  </span>
                </div>

                <form
                  className="flex flex-wrap gap-2"
                  onSubmit={(e) => {
                    e.preventDefault();
                    void addQuestions([draft]);
                  }}
                >
                  <label className="sr-only" htmlFor="new-question">
                    Add a question
                  </label>
                  <input
                    id="new-question"
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    placeholder="Add a question your buyers ask, e.g. best tool for small teams"
                    className="h-10 min-w-0 flex-1 rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
                  />
                  <PlainButton type="submit" variant="primary" className="min-h-10" disabled={saving || !draft.trim()}>
                    {saving ? "Adding…" : "Add question"}
                  </PlainButton>
                </form>
                <div className="flex flex-wrap items-center gap-2 text-[13px] text-sub">
                  <span>Not sure what to track?</span>
                  <button type="button" onClick={suggest} className="font-semibold text-accent-hi cursor-pointer">
                    Let Meelu suggest questions from your data
                  </button>
                </div>
                {error && (
                  <p className="text-sm text-bad">
                    {error} {noCredits && <UpgradeLink credits />}
                  </p>
                )}

                {rows.length === 0 ? (
                  <p className="rounded-xl bg-bg p-5 text-center text-sm text-sub">
                    You have no questions yet. Add the questions your customers ask ChatGPT, Claude or Google.
                  </p>
                ) : (
                  <div className="overflow-x-auto">
                    <div className="min-w-[520px]">
                      <div className="grid grid-cols-[minmax(0,1fr)_repeat(3,84px)] gap-2 border-b border-edge pb-2 text-xs font-semibold text-faint">
                        <span>Question</span>
                        {ENGINES.map((e) => (
                          <span key={e} className="text-center">
                            {PLATFORM[e]}
                          </span>
                        ))}
                      </div>
                      {rows.map((q) => {
                        const m = marks.get(q.id);
                        const on = current?.id === q.id;
                        return (
                          <button
                            key={q.id}
                            type="button"
                            onClick={() => {
                              setSelected(q.id);
                              setEngine(null);
                            }}
                            className={cn(
                              "grid w-full grid-cols-[minmax(0,1fr)_repeat(3,84px)] items-center gap-2 border-b border-edge py-2.5 text-left text-[13.5px] last:border-0 cursor-pointer",
                              on ? "bg-accent-soft" : "hover:bg-panel2/60",
                              !q.enabled && "opacity-60",
                            )}
                          >
                            <span className="flex min-w-0 items-center gap-2 pl-1 font-medium text-ink">
                              {isRunning(q) && <Loader2 size={13} className="shrink-0 animate-spin text-faint" />}
                              <span className="truncate">{q.text}</span>
                            </span>
                            {ENGINES.map((e) => {
                              const mark = MARK[m?.[e] ?? "pending"];
                              return (
                                <span key={e} className="flex justify-center" title={mark.label}>
                                  <span className={cn("inline-flex h-6 w-6 items-center justify-center rounded-md text-xs font-bold", mark.className)}>
                                    {mark.sym}
                                  </span>
                                </span>
                              );
                            })}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </section>

              {current && (
                <AnswerPanel
                  query={current}
                  marks={marks.get(current.id)}
                  engine={engine}
                  onEngine={setEngine}
                  onRemove={() => setRemoving(current)}
                />
              )}
            </div>
          </>
        )}

        <ConfirmDelete
          open={removing !== null}
          onClose={() => setRemoving(null)}
          onConfirm={() => (removing ? stopTracking(removing) : undefined)}
          what="this question and its answers"
        />
      </Page>
    </PageEnter>
  );
}

function AnswerPanel({
  query,
  marks,
  engine,
  onEngine,
  onRemove,
}: {
  query: GeoQuery;
  marks?: Record<GeoPlatform, Mark>;
  engine: GeoPlatform | null;
  onEngine: (e: GeoPlatform) => void;
  onRemove: () => void;
}) {
  const check = finishedCheck(query);
  const answers = check?.aiAnswers ?? [];
  const shownEngine = engine ?? answers.find((a) => a.shown)?.platform ?? ENGINES[0];
  const answer = answers.find((a) => a.platform === shownEngine);
  const when = check ? formatRelative(check.finishedAt ?? check.startedAt) : null;

  return (
    <section className="flex min-w-0 flex-col gap-3 rounded-2xl border border-edge bg-panel p-5">
      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="AI tool">
        {ENGINES.map((e) => {
          const mark = MARK[marks?.[e] ?? "pending"];
          return (
            <button
              key={e}
              type="button"
              role="tab"
              aria-selected={e === shownEngine}
              onClick={() => onEngine(e)}
              className={cn(
                "inline-flex min-h-8 items-center gap-1.5 rounded-full border px-3 text-xs font-semibold cursor-pointer",
                e === shownEngine ? "border-accent bg-accent-soft text-accent-hi" : "border-edge text-sub hover:bg-panel2",
              )}
            >
              {PLATFORM[e]} <span aria-label={mark.label}>{mark.sym}</span>
            </button>
          );
        })}
      </div>
      <span className="text-xs text-faint">
        {PLATFORM[shownEngine]} · {when ? `asked ${when}` : isRunning(query) ? "being asked now" : "not asked yet"}
      </span>
      <h3 className="font-display text-[17px] font-bold text-ink">&ldquo;{query.text}&rdquo;</h3>
      <div className="max-h-64 overflow-y-auto whitespace-pre-wrap rounded-xl bg-bg p-3 text-[13.5px] leading-relaxed text-ink">
        {!check
          ? "Meelu has not asked this yet, so each AI tool's answer will show here after the first check."
          : !answer
            ? "No answer from this AI tool."
            : answer.error
              ? `Could not ask: ${answer.error}`
              : !answer.shown
                ? "This AI tool showed no answer for this question."
                : answer.text}
      </div>
      {check?.suggestion && (
        <>
          <div className="text-[13px] font-semibold text-ink">What Meelu suggests</div>
          <p className="text-[13.5px] text-sub">{check.suggestion}</p>
        </>
      )}
      <div className="mt-1 flex flex-wrap gap-2">
        <Link
          href={`/dashboard/ai-search/${query.id}`}
          className="inline-flex min-h-9 items-center rounded-[10px] bg-accent px-3.5 text-[13px] font-semibold text-white hover:bg-accent-hi"
        >
          See the full check
        </Link>
        <PlainButton variant="ghost" onClick={onRemove}>
          Stop tracking
        </PlainButton>
      </div>
    </section>
  );
}
