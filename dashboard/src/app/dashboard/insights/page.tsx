"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { PageEnter } from "@/components/animate";
import { Spinner } from "@/components/ui";
import { Chip, FilterChip, Page, useAskMeelu } from "@/components/page";
import {
  INSIGHT_AREA_LABEL,
  INSIGHT_KIND_COLOR,
  INSIGHT_KIND_LABEL,
  INSIGHT_KIND_STYLE,
  discussInsightMessage,
  setInsightState,
  useInsights,
  type Insight,
  type InsightArea,
  type InsightKind,
  type InsightState,
} from "@/components/insights";
import { useSiteDesks } from "@/components/agents";
import { usePlan } from "@/features/plan/plan";
import { cn, formatRelative } from "@/lib/utils";
import { shortDate } from "@/lib/numbers";
import { ask as analyticsChips } from "@/features/prompt-chips/analytics";

const AREAS = Object.keys(INSIGHT_AREA_LABEL) as InsightArea[];
const AREA_DESK: Partial<Record<InsightArea, string>> = { social: "social", ai: "geo" };
const KINDS = Object.keys(INSIGHT_KIND_LABEL) as InsightKind[];

export default function InsightsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <Insights />
    </Suspense>
  );
}

function Insights() {
  const params = useSearchParams();
  const { data, loading, error, refresh } = useInsights();
  const { agents } = useSiteDesks();
  const { hasDesk } = usePlan();
  const areas = useMemo(
    () =>
      AREAS.filter((a) => {
        const desk = AREA_DESK[a];
        return !desk || hasDesk(desk);
      }),
    [hasDesk],
  );
  const [area, setArea] = useState<InsightArea | "all">("all");
  const [kind, setKind] = useState<InsightKind | "all">("all");
  const [selected, setSelected] = useState<string | null>(params.get("id"));
  const [states, setStates] = useState<Record<string, InsightState>>({});

  const all = useMemo(
    () =>
      (data?.data ?? [])
        .filter((i) => areas.includes(i.area))
        .map((i) => (states[i.id] ? { ...i, state: states[i.id] } : i)),
    [data, states, areas],
  );
  const inArea = (i: Insight) => area === "all" || i.area === area;
  const inKind = (i: Insight) => kind === "all" || i.kind === kind;
  const list = all.filter((i) => inArea(i) && inKind(i));
  const current = list.find((i) => i.id === selected) ?? list[0] ?? null;

  const mark = async (i: Insight, state: InsightState) => {
    setStates((prev) => ({ ...prev, [i.id]: state }));
    try {
      await setInsightState(i.id, state);
      void refresh();
    } catch {
      setStates((prev) => ({ ...prev, [i.id]: i.state }));
    }
  };

  const currentId = current?.id;
  const currentState = current?.state;
  useEffect(() => {
    if (!currentId || currentState !== "new") return;
    const t = setTimeout(() => {
      setStates((prev) => ({ ...prev, [currentId]: "seen" }));
      void setInsightState(currentId, "seen").catch(() => {});
    }, 1500);
    return () => clearTimeout(t);
  }, [currentId, currentState]);

  return (
    <PageEnter>
      <Page
        title="Insights"
        subtitle="Meelu's analysts look at your data and note what they find, and there is nothing here you need to approve. Each insight shows its evidence and how Meelu worked it out."
        askAction="ask-analytics"
        askTitle="Ask Meelu — Insights"
        askChips={analyticsChips}
        askHint="Ask about your traffic, search or signups, or about any insight on this page."
        wide
      >
        <div className="flex flex-col gap-3">
          <div role="group" aria-label="Filter by area" className="flex flex-wrap items-center gap-2">
            <span className="w-12 text-[13px] font-semibold text-faint">About</span>
            <FilterChip active={area === "all"} onClick={() => setArea("all")}>
              Everything · {all.filter(inKind).length}
            </FilterChip>
            {areas.map((a) => (
              <FilterChip key={a} active={area === a} onClick={() => setArea(a)}>
                {INSIGHT_AREA_LABEL[a]} · {all.filter((i) => i.area === a && inKind(i)).length}
              </FilterChip>
            ))}
          </div>
          <div role="group" aria-label="Filter by kind" className="flex flex-wrap items-center gap-2">
            <span className="w-12 text-[13px] font-semibold text-faint">Kind</span>
            <FilterChip active={kind === "all"} onClick={() => setKind("all")} color="#94a3b8">
              All · {all.filter(inArea).length}
            </FilterChip>
            {KINDS.map((k) => (
              <FilterChip key={k} active={kind === k} onClick={() => setKind(k)} color={INSIGHT_KIND_COLOR[k]}>
                {INSIGHT_KIND_LABEL[k]} · {all.filter((i) => i.kind === k && inArea(i)).length}
              </FilterChip>
            ))}
          </div>
        </div>

        {error && <p className="text-sm text-bad">{error}</p>}

        {loading && !data ? (
          <Spinner />
        ) : list.length === 0 ? (
          <div className="rounded-2xl border border-edge bg-panel p-6 text-sub">
            {all.length === 0 ? (
              "There are no insights yet. Turn on the Analytics desk and connect Search Console or Google Analytics. Its agents will then check your data every few days and save what they find here."
            ) : (
              <>
                No insights match these filters.{" "}
                <button
                  type="button"
                  onClick={() => {
                    setArea("all");
                    setKind("all");
                  }}
                  className="font-semibold text-accent-hi cursor-pointer"
                >
                  Clear filters
                </button>
              </>
            )}
          </div>
        ) : (
          <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
            <div className="flex flex-col gap-2">
              {list.map((i) => {
                const active = current?.id === i.id;
                const big = i.facts[0]?.value;
                return (
                  <button
                    key={i.id}
                    type="button"
                    onClick={() => setSelected(i.id)}
                    className={cn(
                      "flex w-full items-center gap-3.5 rounded-[14px] border bg-panel px-4 py-3.5 text-left transition-colors cursor-pointer",
                      active ? "border-accent shadow-[0_0_0_3px_#eef2ff]" : "border-edge hover:border-edge2",
                    )}
                  >
                    <div className="min-w-0 flex-1">
                      <div className="mb-1 flex flex-wrap items-center gap-2">
                        <Chip className={INSIGHT_KIND_STYLE[i.kind]}>{INSIGHT_KIND_LABEL[i.kind]}</Chip>
                        <span className="text-xs text-faint">
                          {agents.get(i.agentKey)?.name ?? "Meelu"} · {formatRelative(i.createdAt)}
                        </span>
                        {i.state === "new" && <span className="h-2 w-2 rounded-full bg-accent" title="New" />}
                      </div>
                      <div className="font-semibold text-ink">{i.title}</div>
                    </div>
                    {big && (
                      <div className="shrink-0 font-display text-xl font-bold" style={{ color: INSIGHT_KIND_COLOR[i.kind] }}>
                        {big}
                      </div>
                    )}
                  </button>
                );
              })}
            </div>
            {current && <Detail i={current} onMark={(s) => void mark(current, s)} />}
          </div>
        )}
      </Page>
    </PageEnter>
  );
}

function Detail({ i, onMark }: { i: Insight; onMark: (state: InsightState) => void }) {
  const ask = useAskMeelu();
  const fbNote =
    i.state === "useful" || i.state === "not_useful" ? "Thanks, your answer helps Meelu's analysts get better." : "";
  return (
    <section className="flex flex-col gap-4 self-start rounded-2xl border border-edge bg-panel p-6 lg:sticky lg:top-8">
      <div>
        <div className="mb-2 flex flex-wrap gap-2">
          <Chip className={INSIGHT_KIND_STYLE[i.kind]}>{INSIGHT_KIND_LABEL[i.kind]}</Chip>
          <Chip>{INSIGHT_AREA_LABEL[i.area]}</Chip>
          <Chip className={i.confidence === "high" ? "bg-[#ecfdf5] text-good" : "bg-[#fffbeb] text-warn"}>
            {i.confidence === "high" ? "High" : "Moderate"} confidence
          </Chip>
        </div>
        <h2 className="font-display text-[22px] font-bold leading-snug text-ink">{i.title}</h2>
        <p className="mt-2 text-[15px] text-sub">{i.body}</p>
      </div>
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-[13px] text-sub">
        <span>
          <span className="text-faint">Measured:</span> {i.metric}
        </span>
        <span>
          <span className="text-faint">Period:</span> {i.period}
        </span>
        {i.event && (
          <span>
            <span className="text-faint">Linked to:</span> {i.eventDate && <b className="text-ink">{shortDate(i.eventDate)}</b>}{" "}
            {i.event}
          </span>
        )}
      </div>
      {i.facts.length > 0 && (
        <div className="grid grid-cols-[repeat(auto-fit,minmax(130px,1fr))] gap-2.5">
          {i.facts.map((f) => (
            <div key={`${f.value}-${f.label}`} className="rounded-[12px] bg-bg p-3">
              <div className="font-display text-xl font-bold text-ink">{f.value}</div>
              <div className="text-xs text-faint">{f.label}</div>
            </div>
          ))}
        </div>
      )}
      <div className="rounded-[14px] border border-edge p-4">
        <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-faint">How Meelu worked this out</div>
        <div className="text-sm text-ink">{i.how}</div>
      </div>
      {i.suggestionRef && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-[14px] bg-accent-soft p-4">
          <div className="text-sm">
            <span className="text-sub">Led to a suggestion:</span> <b className="text-ink">{i.suggestionRef}</b>
          </div>
          <Link
            href="/dashboard/suggestions"
            className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2"
          >
            Open
          </Link>
        </div>
      )}
      <button
        type="button"
        onClick={() =>
          ask({
            askAction: "ask-analytics",
            askTitle: `Discuss: ${i.title.length > 50 ? `${i.title.slice(0, 47)}…` : i.title}`,
            autoStart: discussInsightMessage(i),
            taskKey: `insight:${i.id}`,
          })
        }
        className="inline-flex min-h-10 items-center justify-center self-start rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi cursor-pointer"
      >
        Discuss with Meelu
      </button>
      <div className="flex flex-wrap items-center gap-2 border-t border-edge pt-3">
        <span className="text-[13px] text-faint">Was this useful?</span>
        <button
          type="button"
          onClick={() => onMark("useful")}
          aria-pressed={i.state === "useful"}
          className={cn(
            "inline-flex min-h-9 items-center rounded-[10px] px-3.5 text-sm font-semibold cursor-pointer",
            i.state === "useful" ? "bg-accent text-white" : "border border-edge2 bg-panel text-ink hover:bg-panel2",
          )}
        >
          Useful
        </button>
        <button
          type="button"
          onClick={() => onMark("not_useful")}
          aria-pressed={i.state === "not_useful"}
          className={cn(
            "inline-flex min-h-9 items-center rounded-[10px] px-3.5 text-sm font-semibold cursor-pointer",
            i.state === "not_useful" ? "bg-accent text-white" : "border border-edge2 bg-panel text-ink hover:bg-panel2",
          )}
        >
          Not useful
        </button>
        {fbNote && <span className="text-[13px] text-faint">{fbNote}</span>}
      </div>
    </section>
  );
}
