"use client";

import { Check } from "lucide-react";
import { Chip, Evidence } from "./page";
import {
  IMPACT_STYLE,
  TYPE_LABEL,
  TYPE_STYLE,
  pathOf,
  type SiteSuggestion,
} from "./suggestions";

export type SuggestionOutcome = "working" | "discarded";

export function SuggestionCard({
  suggestion: s,
  outcome,
  onFixNow,
  onDiscard,
  onOpenChat,
  busy,
}: {
  suggestion: SiteSuggestion;
  outcome?: SuggestionOutcome;
  onFixNow: () => void;
  onDiscard: () => void;
  onOpenChat: () => void;
  busy?: boolean;
}) {
  if (outcome === "working") {
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-edge bg-panel p-[18px]">
        <span className="flex items-center gap-2.5 font-semibold text-good">
          <Check size={20} strokeWidth={2.4} aria-hidden />
          Meelu is on it: {s.title}
        </span>
        <button
          type="button"
          onClick={onOpenChat}
          className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 cursor-pointer"
        >
          Open chat
        </button>
      </div>
    );
  }
  if (outcome === "discarded") {
    return (
      <div className="rounded-2xl border border-edge bg-panel p-[18px] text-faint">Discarded: {s.title}</div>
    );
  }
  const pages = s.pages.slice(0, 3).map(pathOf).join(", ");
  return (
    <div className="rounded-2xl border border-edge bg-panel p-[18px]">
      <div className="mb-2 flex flex-wrap gap-2">
        <Chip className={TYPE_STYLE[s.type]}>{TYPE_LABEL[s.type]}</Chip>
        <Chip className={IMPACT_STYLE[s.impact]}>{s.impact} impact</Chip>
      </div>
      <h3 className="mb-1 font-display text-[17px] font-bold text-ink">{s.title}</h3>
      <p className="mb-3 text-sub">{s.why}</p>
      {(s.facts.length > 0 || pages) && (
        <div className="mb-3.5 flex flex-wrap gap-2">
          {s.facts.slice(0, 3).map((f) => (
            <Evidence key={`${f.value}-${f.label}`} value={f.value} label={f.label} />
          ))}
          {s.facts.length < 3 && pages && (
            <Evidence value={`${s.pages.length} page${s.pages.length === 1 ? "" : "s"}`} label={pages} />
          )}
        </div>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={onFixNow}
          className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-50 cursor-pointer"
        >
          Fix now
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={onDiscard}
          className="inline-flex min-h-10 items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2 disabled:opacity-50 cursor-pointer"
        >
          Discard
        </button>
      </div>
    </div>
  );
}
