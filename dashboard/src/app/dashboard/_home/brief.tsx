"use client";

import { useCallback, useMemo, useState } from "react";
import Link from "next/link";
import { Check, Loader2, MessageCircle } from "lucide-react";
import { useAskMeelu } from "@/components/page";
import { DESK_LABEL } from "@/components/desks";
import { usePlan } from "@/features/plan/plan";
import { useSiteSuggestions, type SiteSuggestion } from "@/components/suggestions";
import { discussInsightMessage, setInsightState, useInsights, type Insight } from "@/components/insights";
import { Spinner } from "@/components/ui";
import { cn, formatRelative } from "@/lib/utils";
import { firstSentence, type HomeAgent } from "./lib";

type Slot = "fix" | "opportunity" | "insight";

type Outcome = "working" | "discarded" | "discussed" | "read";

interface BriefItem {
  key: string;
  slot: Slot;
  title: string;
  detail: string;
  meta: string;
  suggestion?: SiteSuggestion;
  insight?: Insight;
}

const SLOT_LABEL: Record<Slot, string> = {
  fix: "Fix this first",
  opportunity: "Best opportunity",
  insight: "Worth knowing",
};

const SLOT_TONE: Record<Slot, string> = {
  fix: "text-bad",
  opportunity: "text-accent-hi",
  insight: "text-good",
};

const OUTCOME_TEXT: Record<Outcome, { text: string; tone: string }> = {
  working: {
    text: "Meelu is working on it in the chat, and nothing on your site changes until you approve it.",
    tone: "text-accent-hi",
  },
  discarded: { text: "Discarded.", tone: "text-faint" },
  discussed: { text: "Opened in the chat.", tone: "text-accent-hi" },
  read: { text: "Marked as read.", tone: "text-faint" },
};

const PRIORITY_RANK: Record<string, number> = { p0: 0, p1: 1, p2: 2, p3: 3 };

function bySeverity(a: SiteSuggestion, b: SiteSuggestion): number {
  const rank = (PRIORITY_RANK[a.priority] ?? 2) - (PRIORITY_RANK[b.priority] ?? 2);
  if (rank !== 0) return rank;
  return (b.createdAt ?? "").localeCompare(a.createdAt ?? "");
}

function suggestionMeta(s: SiteSuggestion, agents: Map<string, HomeAgent>): string {
  const source = s.source === "issue" ? (agents.get("site-audit")?.name ?? "Site audit") : DESK_LABEL[s.desk];
  const parts = [source];
  if (s.createdAt) parts.push(formatRelative(s.createdAt));
  parts.push(`${s.impact} impact`);
  return parts.join(" · ");
}

export function useBrief({ agents, quickWinOnly }: { agents: Map<string, HomeAgent>; quickWinOnly: boolean }) {
  const sugg = useSiteSuggestions();
  const insights = useInsights();
  const ask = useAskMeelu();
  const [kept, setKept] = useState<Record<string, BriefItem>>({});
  const [outcomes, setOutcomes] = useState<Record<string, Outcome>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const newInsights = useMemo(() => (insights.data?.data ?? []).filter((i) => i.state === "new"), [insights.data]);

  const items = useMemo(() => {
    const open = sugg.suggestions;
    const keptSuggestions = Object.values(kept)
      .map((k) => k.suggestion)
      .filter((s): s is SiteSuggestion => !!s && !open.some((o) => o.key === s.key));
    const candidates = [...open, ...keptSuggestions];
    const fix = candidates.filter((s) => s.type === "fix").sort(bySeverity)[0];
    const toItem = (s: SiteSuggestion, slot: Slot): BriefItem => ({
      key: s.key,
      slot,
      title: s.title,
      detail: firstSentence(s.why),
      meta: suggestionMeta(s, agents),
      suggestion: s,
    });
    if (quickWinOnly) return fix ? [toItem(fix, "fix")] : [];
    const opportunity = candidates.find((s) => s.type !== "fix");
    const keptInsights = Object.values(kept)
      .map((k) => k.insight)
      .filter((i): i is Insight => !!i && !newInsights.some((n) => n.id === i.id));
    const insight = [...newInsights, ...keptInsights].sort((a, b) => b.createdAt.localeCompare(a.createdAt))[0];
    const list: BriefItem[] = [];
    if (fix) list.push(toItem(fix, "fix"));
    if (opportunity) list.push(toItem(opportunity, "opportunity"));
    if (insight) {
      const agent = agents.get(insight.agentKey);
      list.push({
        key: `insight:${insight.id}`,
        slot: "insight",
        title: insight.title,
        detail: firstSentence(insight.body),
        meta: [agent?.name ?? "Analytics", formatRelative(insight.createdAt)].join(" · "),
        insight,
      });
    }
    return list;
  }, [sugg.suggestions, kept, newInsights, agents, quickWinOnly]);

  const refreshSuggestions = sugg.refresh;
  const refreshInsights = insights.refresh;
  const refresh = useCallback(
    () => Promise.all([refreshSuggestions(), refreshInsights()]).then(() => undefined),
    [refreshSuggestions, refreshInsights],
  );

  const act = async (item: BriefItem, outcome: Outcome, work: () => Promise<unknown>) => {
    setBusy(item.key);
    setError(null);
    try {
      await work();
      setKept((prev) => ({ ...prev, [item.key]: item }));
      setOutcomes((prev) => ({ ...prev, [item.key]: outcome }));
      void sugg.refresh();
      void insights.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
    } finally {
      setBusy(null);
    }
  };

  const fixNow = (item: BriefItem) => item.suggestion && void act(item, "working", () => sugg.fixNow(item.suggestion!));
  const discard = (item: BriefItem) =>
    item.suggestion && void act(item, "discarded", () => sugg.discard(item.suggestion!));
  const discuss = (item: BriefItem) => {
    const i = item.insight;
    if (!i) return;
    ask({
      askAction: "ask-analytics",
      askTitle: `Discuss: ${i.title.slice(0, 50)}`,
      autoStart: discussInsightMessage(i),
      taskKey: `insight:${i.id}`,
    });
    void act(item, "discussed", () => setInsightState(i.id, "seen"));
  };
  const read = (item: BriefItem) => item.insight && void act(item, "read", () => setInsightState(item.insight!.id, "seen"));

  const undo = async (item: BriefItem) => {
    setBusy(item.key);
    setError(null);
    try {
      if (item.suggestion) await sugg.restore(item.suggestion);
      if (item.insight) await setInsightState(item.insight.id, "new");
      setOutcomes((prev) => {
        const next = { ...prev };
        delete next[item.key];
        return next;
      });
      void sugg.refresh();
      void insights.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not undo. Try again.");
    } finally {
      setBusy(null);
    }
  };

  const left = items.filter((i) => !outcomes[i.key]).length;
  const shownSuggestions = items.filter((i) => i.suggestion && sugg.suggestions.some((s) => s.key === i.key)).length;
  const shownInsights = items.filter((i) => i.insight && newInsights.some((n) => n.id === i.insight!.id)).length;

  return {
    items,
    outcomes,
    left,
    busy,
    error: error ?? (sugg.error && insights.error ? sugg.error : null),
    loading: (sugg.loading && sugg.suggestions.length === 0) || (insights.loading && !insights.data),
    openSuggestions: sugg.suggestions.length,
    newInsights: newInsights.length,
    moreSuggestions: Math.max(0, sugg.suggestions.length - shownSuggestions),
    moreInsights: Math.max(0, newInsights.length - shownInsights),
    refresh,
    fixNow,
    discard,
    discuss,
    read,
    undo: (item: BriefItem) => void undo(item),
  };
}

export type Brief = ReturnType<typeof useBrief>;

export function BriefList({ brief, quickWin }: { brief: Brief; quickWin?: boolean }) {
  if (brief.loading) return <Spinner className="py-10" />;
  return (
    <section aria-label="Today's brief" className="flex flex-col gap-3">
      {brief.error && <p className="text-sm text-bad">{brief.error}</p>}
      {brief.items.map((item, n) => (
        <BriefCard key={item.key} item={item} n={n + 1} brief={brief} quickWin={quickWin} />
      ))}
      {!quickWin && brief.items.length > 0 && brief.left === 0 && (
        <div className="rise flex items-center gap-3 rounded-2xl border border-[#a7f3d0] bg-[#ecfdf5] px-[22px] py-[18px]">
          <Check size={22} className="shrink-0 text-good" strokeWidth={2.4} aria-hidden />
          <div className="text-[#065f46]">
            <b>You&apos;re done for today.</b> Your agents keep working, and anything new they find will show up here.
          </div>
        </div>
      )}
      {!quickWin && brief.items.length === 0 && (
        <div className="rounded-[18px] border border-edge bg-panel px-6 py-5">
          <div className="font-semibold text-ink">Nothing needs you today.</div>
          <p className="mt-1 text-sub">
            Your agents have found nothing new. When they do, it will show up here with the data behind it.
          </p>
        </div>
      )}
    </section>
  );
}

function BriefCard({ item, n, brief, quickWin }: { item: BriefItem; n: number; brief: Brief; quickWin?: boolean }) {
  const outcome = brief.outcomes[item.key];
  const done = !!outcome;
  const busy = brief.busy === item.key;
  return (
    <article
      className={cn(
        "flex gap-[18px] rounded-[18px] border border-edge transition-colors",
        done ? "bg-bg px-6 py-4" : "bg-panel px-6 py-[22px]",
      )}
    >
      <div
        aria-hidden
        className={cn(
          "w-[26px] shrink-0 font-display font-extrabold leading-[1.15]",
          done ? "text-[22px] text-edge2" : "text-[30px] text-[#a5b4fc]",
        )}
      >
        {n}
      </div>
      <div className="min-w-0 flex-1">
        <div className={cn("text-xs font-bold uppercase tracking-[.04em]", done ? "text-faint" : SLOT_TONE[item.slot])}>
          {quickWin ? "Quick win from the first check" : SLOT_LABEL[item.slot]}
        </div>
        <h3
          className={cn(
            "mt-1 font-display",
            done
              ? "text-[15px] font-normal text-faint line-through decoration-edge2"
              : "text-lg font-bold leading-snug text-ink",
          )}
        >
          {item.title}
        </h3>
        {!done && <p className="mt-1 text-[15px] text-[#334155]">{item.detail}</p>}
        <div className="mb-3.5 mt-1.5 text-[13px] text-faint">{item.meta}</div>
        {done ? (
          <div className="flex flex-wrap items-center gap-2.5 text-sm">
            <span className={cn("font-semibold", OUTCOME_TEXT[outcome].tone)}>{OUTCOME_TEXT[outcome].text}</span>
            <button
              type="button"
              onClick={() => brief.undo(item)}
              disabled={busy}
              className="inline-flex min-h-9 cursor-pointer items-center gap-1.5 px-0.5 font-semibold text-accent-hi hover:text-[#312e81] disabled:opacity-60"
            >
              {busy && <Loader2 size={13} className="animate-spin" aria-hidden />}
              Undo
            </button>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {item.suggestion && (
              <>
                <button
                  type="button"
                  onClick={() => brief.fixNow(item)}
                  disabled={busy}
                  className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
                >
                  {busy && <Loader2 size={14} className="animate-spin" aria-hidden />}
                  Fix now
                </button>
                <button
                  type="button"
                  onClick={() => brief.discard(item)}
                  disabled={busy}
                  className="inline-flex min-h-10 cursor-pointer items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2 disabled:opacity-60"
                >
                  Discard
                </button>
              </>
            )}
            {item.insight && (
              <>
                <button
                  type="button"
                  onClick={() => brief.discuss(item)}
                  disabled={busy}
                  className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
                >
                  <MessageCircle size={16} aria-hidden />
                  Discuss with Meelu
                </button>
                <button
                  type="button"
                  onClick={() => brief.read(item)}
                  disabled={busy}
                  className="inline-flex min-h-10 cursor-pointer items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2 disabled:opacity-60"
                >
                  Got it
                </button>
              </>
            )}
          </div>
        )}
      </div>
    </article>
  );
}

export function MoreLinks({ brief }: { brief: Brief }) {
  const { canOpen } = usePlan();
  const cls =
    "flex min-h-11 flex-[1_1_200px] items-center justify-between gap-2.5 rounded-[14px] border border-edge bg-panel px-[18px] py-3.5 font-semibold text-ink hover:border-[#a5b4fc]";
  return (
    <nav aria-label="Everything else" className="flex flex-wrap gap-2.5">
      {canOpen("/dashboard/suggestions") && (
        <Link href="/dashboard/suggestions" className={cls}>
          {brief.moreSuggestions > 0 ? `${brief.moreSuggestions} more in Suggestions` : "Open Suggestions"}
          <span className="text-accent-hi">Open →</span>
        </Link>
      )}
      {brief.moreInsights > 0 && canOpen("/dashboard/insights") && (
        <Link href="/dashboard/insights" className={cls}>
          {brief.moreInsights} more in Insights
          <span className="text-accent-hi">Open →</span>
        </Link>
      )}
    </nav>
  );
}
