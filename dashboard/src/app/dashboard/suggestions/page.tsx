"use client";

import { Suspense, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { PageEnter } from "@/components/animate";
import { Spinner } from "@/components/ui";
import { Chip, Evidence, FilterChip, MeeluAvatar, Page } from "@/components/page";
import { DESK_COLOR, DESK_LABEL } from "@/components/desks";
import {
  FIX_NOW_NEXT,
  IMPACT_STYLE,
  SUGGESTION_DESKS,
  canRaiseTicket,
  TYPE_LABEL,
  TYPE_STYLE,
  pathOf,
  useSiteSuggestions,
  type SiteSuggestion,
  type SuggestionDesk,
  type SuggestionType,
} from "@/components/suggestions";
import { cn, formatRelative } from "@/lib/utils";
import { useApi } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { plainChips } from "@/features/prompt-chips/lib";

type SuggestionOutcome = "working" | "discarded";

const TYPES: SuggestionType[] = ["fix", "write", "improve", "link"];

const STARTERS = plainChips([
  "Which 3 should I do this week?",
  "Show only things I can do in under 10 minutes",
  "Which of these could bring the most visitors?",
]);

const OUTCOME_LABEL: Record<SuggestionOutcome, string> = {
  working: "Meelu is working on it",
  discarded: "Discarded",
};

function deskFromParam(value: string | null): SuggestionDesk | "all" {
  return SUGGESTION_DESKS.find((d) => d === value) ?? "all";
}

export default function SuggestionsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <Suggestions />
    </Suspense>
  );
}

function Suggestions() {
  const params = useSearchParams();
  const deskParam = params.get("desk");
  const sugg = useSiteSuggestions();
  const [desk, setDesk] = useState<SuggestionDesk | "all">(deskFromParam(deskParam));
  const [seenDeskParam, setSeenDeskParam] = useState(deskParam);
  if (deskParam !== seenDeskParam) {
    setSeenDeskParam(deskParam);
    setDesk(deskFromParam(deskParam));
  }
  const [type, setType] = useState<SuggestionType | "all">("all");
  const [selected, setSelected] = useState<string | null>(params.get("id"));
  const [outcomes, setOutcomes] = useState<Record<string, SuggestionOutcome>>({});
  const [kept, setKept] = useState<Record<string, SiteSuggestion>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const all = useMemo(() => {
    const extra = Object.values(kept).filter((k) => !sugg.suggestions.some((s) => s.key === k.key));
    return [...sugg.suggestions, ...extra];
  }, [sugg.suggestions, kept]);

  const inDesk = (s: SiteSuggestion) => desk === "all" || s.desk === desk;
  const inType = (s: SiteSuggestion) => type === "all" || s.type === type;
  const list = all.filter((s) => inDesk(s) && inType(s));
  const current = list.find((s) => s.key === selected) ?? list[0] ?? null;
  const waiting = sugg.suggestions.length;

  const act = async (s: SiteSuggestion, outcome: SuggestionOutcome | "undo") => {
    setBusy(true);
    setError(null);
    try {
      if (outcome === "working") {
        if (!(await sugg.fixNow(s))) return;
      } else if (outcome === "discarded") await sugg.discard(s);
      else await sugg.restore(s);
      setKept((prev) => ({ ...prev, [s.key]: s }));
      setOutcomes((prev) => {
        const next = { ...prev };
        if (outcome === "undo") delete next[s.key];
        else next[s.key] = outcome;
        return next;
      });
      void sugg.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  };

  return (
    <PageEnter>
      <Page
        title="Suggestions"
        subtitle={`Your agents found ${waiting} suggestions. Approve the ones you like, and nothing changes on your site until you say yes.`}
        askAction="ask-overview"
        askTitle="Ask Meelu — Suggestions"
        askChips={STARTERS}
        askHint="Ask which suggestions to do first, or ask Meelu to explain one."
        wide
      >
        <div className="flex flex-col gap-3">
          <div role="group" aria-label="Filter by desk" className="flex flex-wrap items-center gap-2">
            <span className="w-12 text-[13px] font-semibold text-faint">Desk</span>
            <FilterChip active={desk === "all"} onClick={() => setDesk("all")} color="#94a3b8">
              All desks · {all.filter(inType).length}
            </FilterChip>
            {SUGGESTION_DESKS.map((d) => (
              <FilterChip key={d} active={desk === d} onClick={() => setDesk(d)} color={DESK_COLOR[d]}>
                {DESK_LABEL[d]} · {all.filter((s) => s.desk === d && inType(s)).length}
              </FilterChip>
            ))}
          </div>
          <div role="group" aria-label="Filter by type" className="flex flex-wrap items-center gap-2">
            <span className="w-12 text-[13px] font-semibold text-faint">Type</span>
            <FilterChip active={type === "all"} onClick={() => setType("all")}>
              All · {all.filter(inDesk).length}
            </FilterChip>
            {TYPES.map((t) => (
              <FilterChip key={t} active={type === t} onClick={() => setType(t)}>
                {TYPE_LABEL[t]} · {all.filter((s) => s.type === t && inDesk(s)).length}
              </FilterChip>
            ))}
          </div>
        </div>

        {sugg.loading && all.length === 0 ? (
          <Spinner />
        ) : sugg.error && all.length === 0 ? (
          <div className="rounded-2xl border border-edge bg-panel p-6 text-sub">
            Meelu could not load suggestions: {sugg.error}{" "}
            <button type="button" onClick={() => void sugg.refresh()} className="font-semibold text-accent-hi cursor-pointer">
              Try again
            </button>
          </div>
        ) : list.length === 0 ? (
          <div className="rounded-2xl border border-edge bg-panel p-6 text-sub">
            {all.length === 0 ? (
              "Nothing is waiting for you right now. Your agents will add suggestions here when they find them."
            ) : (
              <>
                No suggestions match these filters.{" "}
                <button
                  type="button"
                  onClick={() => {
                    setDesk("all");
                    setType("all");
                  }}
                  className="font-semibold text-accent-hi cursor-pointer"
                >
                  Clear filters
                </button>
              </>
            )}
          </div>
        ) : (
          <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
            <div className="flex flex-col gap-2">
              {list.map((s) => {
                const outcome = outcomes[s.key];
                const active = current?.key === s.key;
                return (
                  <button
                    key={s.key}
                    type="button"
                    onClick={() => setSelected(s.key)}
                    className={cn(
                      "w-full rounded-[14px] border bg-panel px-4 py-3.5 text-left transition-colors cursor-pointer",
                      active ? "border-accent shadow-[0_0_0_3px_#eef2ff]" : "border-edge hover:border-edge2",
                      outcome && "opacity-70",
                    )}
                  >
                    <div className="mb-1 flex flex-wrap items-center gap-2">
                      <Chip className={TYPE_STYLE[s.type]}>{TYPE_LABEL[s.type]}</Chip>
                      <span className="inline-flex items-center gap-1.5 text-xs text-faint">
                        <span className="h-2 w-2 rounded-full" style={{ background: DESK_COLOR[s.desk] }} aria-hidden />
                        {DESK_LABEL[s.desk]}
                      </span>
                      {outcome && (
                        <span className={cn("ml-auto text-xs font-semibold", outcome === "working" ? "text-accent-hi" : "text-faint")}>
                          {OUTCOME_LABEL[outcome]}
                        </span>
                      )}
                    </div>
                    <div className="font-semibold text-ink">{s.title}</div>
                    <div className="line-clamp-1 text-[13px] text-sub">{s.why}</div>
                  </button>
                );
              })}
            </div>

            {current && (
              <Detail
                s={current}
                outcome={outcomes[current.key]}
                busy={busy}
                error={error}
                onFixNow={() => void act(current, "working")}
                onDiscard={() => void act(current, "discarded")}
                onUndo={() => void act(current, "undo")}
                onOpenChat={() => sugg.openChat(current)}
                onRaiseTicket={canRaiseTicket(current) ? () => sugg.raiseTicket(current) : undefined}
              />
            )}
          </div>
        )}
      </Page>
    </PageEnter>
  );
}

function Detail({
  s,
  outcome,
  busy,
  error,
  onFixNow,
  onDiscard,
  onUndo,
  onOpenChat,
  onRaiseTicket,
}: {
  s: SiteSuggestion;
  outcome?: SuggestionOutcome;
  busy: boolean;
  error: string | null;
  onFixNow: () => void;
  onDiscard: () => void;
  onUndo: () => void;
  onOpenChat: () => void;
  onRaiseTicket?: () => void;
}) {
  const { data: site } = useApi<SiteProfile>("/api/v1/site");
  const siteOrigin = site?.domain ? `https://${site.domain.replace(/^https?:\/\//, "").replace(/\/$/, "")}` : null;
  return (
    <section
      aria-label="Suggestion detail"
      className="flex flex-col gap-4 self-start rounded-2xl border border-edge bg-panel p-6 lg:sticky lg:top-8"
    >
      <div className="flex flex-wrap gap-2">
        <Chip className={TYPE_STYLE[s.type]}>{TYPE_LABEL[s.type]}</Chip>
        <Chip className={IMPACT_STYLE[s.impact]}>{s.impact} impact</Chip>
      </div>
      <h2 className="font-display text-[22px] font-bold leading-snug text-ink">{s.title}</h2>
      <p className="text-[15px] text-sub">{s.why}</p>
      {s.body && (
        <div>
          <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-faint">What Meelu suggests</div>
          <p className="whitespace-pre-line text-[15px] text-ink">{s.body}</p>
        </div>
      )}
      {s.quote && (
        <div>
          <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-faint">{s.quote.label}</div>
          <blockquote className="border-l-2 border-edge2 pl-3 text-[15px] text-ink">{s.quote.text}</blockquote>
        </div>
      )}
      {(s.facts.length > 0 || s.route) && (
        <div>
          <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-faint">The evidence</div>
          <div className="flex flex-wrap gap-2">
            {s.facts.map((f) => (
              <Evidence key={`${f.value}-${f.label}`} value={f.value} label={f.label} />
            ))}
            {s.route && (
              <Evidence
                value={
                  <span className="break-all font-mono text-[13px] font-semibold">
                    {pathOf(s.route.from)} → {pathOf(s.route.to)}
                  </span>
                }
                label="from page → to page"
              />
            )}
          </div>
        </div>
      )}
      {s.pages.length > 0 && !s.route && (
        <div>
          <div className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-faint">
            Page{s.pages.length === 1 ? "" : "s"} involved
          </div>
          <ul className="flex flex-col gap-1">
            {s.pages.slice(0, 10).map((u) => {
              const href = u.startsWith("http") ? u : siteOrigin ? `${siteOrigin}${u.startsWith("/") ? "" : "/"}${u}` : null;
              return (
                <li key={u} className="truncate font-mono text-[13px]" title={href ?? u}>
                  {href ? (
                    <a
                      href={href}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-accent-hi underline decoration-accent-soft underline-offset-2 hover:decoration-accent-hi"
                    >
                      {href.replace(/^https?:\/\//, "")}
                    </a>
                  ) : (
                    <span className="text-ink">{u}</span>
                  )}
                </li>
              );
            })}
            {s.pages.length > 10 && <li className="text-[13px] text-faint">and {s.pages.length - 10} more</li>}
          </ul>
        </div>
      )}
      <div className="rounded-[14px] bg-accent-soft p-4">
        <div className="mb-1 text-[13px] font-semibold text-accent-hi">When you click Fix now</div>
        <div className="text-sm text-ink">{FIX_NOW_NEXT[s.type]}</div>
      </div>
      {error && <p className="text-sm text-bad">{error}</p>}
      {s.ticketUrl && (
        <p className="text-sm text-sub">
          A ticket is open for this.{" "}
          <a
            href={s.ticketUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="font-semibold text-accent-hi underline decoration-accent-soft underline-offset-2 hover:decoration-accent-hi"
          >
            Open the ticket
          </a>
        </p>
      )}
      {outcome ? (
        <div className="flex flex-wrap items-center gap-3">
          <span className={cn("font-semibold", outcome === "working" ? "text-accent-hi" : "text-faint")}>
            {OUTCOME_LABEL[outcome]}
          </span>
          {outcome === "working" && (
            <button
              type="button"
              onClick={onOpenChat}
              className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 cursor-pointer"
            >
              Open chat
            </button>
          )}
          {outcome === "discarded" && (
            <button
              type="button"
              disabled={busy}
              onClick={onUndo}
              className="inline-flex min-h-10 items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2 cursor-pointer"
            >
              Undo
            </button>
          )}
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={onFixNow}
            className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-50 cursor-pointer"
          >
            Fix now
          </button>
          {onRaiseTicket && !s.ticketUrl && (
            <button
              type="button"
              disabled={busy}
              onClick={onRaiseTicket}
              className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
            >
              Raise issue
            </button>
          )}
          <button
            type="button"
            disabled={busy}
            onClick={onDiscard}
            className="inline-flex min-h-10 items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2 disabled:opacity-50 cursor-pointer"
          >
            Discard
          </button>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2 border-t border-edge pt-3 text-[13px] text-faint">
        <MeeluAvatar size={22} />
        Found by the {DESK_LABEL[s.desk]} desk
        {s.createdAt ? ` · ${formatRelative(s.createdAt)}` : ""} ·{" "}
        <Link href="/dashboard" className="font-semibold text-accent-hi">
          Back to Home
        </Link>
      </div>
    </section>
  );
}
