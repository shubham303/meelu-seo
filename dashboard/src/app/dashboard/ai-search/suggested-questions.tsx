"use client";

import { useState } from "react";
import { Check, Loader2, X } from "lucide-react";
import { PlainButton } from "@/components/view-tiles";
import { api, useApi } from "@/lib/use-api";
import type { GeoQuery, GeoQueryState } from "@/lib/types";
import { usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";

export function SuggestedQuestions({ onTracked }: { onTracked: () => Promise<void> }) {
  const suggested = useApi<GeoQuery[]>("/api/v1/geo/queries?state=suggested");
  const discarded = useApi<GeoQuery[]>("/api/v1/geo/queries?state=discarded");
  const { hasDesk } = usePlan();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const rows = suggested.data ?? [];
  const gone = discarded.data ?? [];
  if (rows.length === 0 && gone.length === 0) return null;

  const move = async (ids: string[], state: GeoQueryState) => {
    if (state === "tracked" && !hasDesk("geo")) {
      showPaywall();
      return;
    }
    setBusy(ids.length > 1 ? "all" : ids[0]);
    setError(null);
    try {
      for (const id of ids) {
        await api(`/api/v1/geo/queries/${id}`, { method: "PATCH", body: { state } });
      }
      await Promise.all([suggested.refresh(), discarded.refresh(), state === "tracked" ? onTracked() : undefined]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The change did not save. Try again.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="flex flex-col gap-3 rounded-2xl border border-edge bg-panel p-5" aria-label="Suggested questions">
      {rows.length > 0 && (
        <>
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="font-display text-lg font-bold text-ink">
              Suggested questions{" "}
              <span className="text-[13px] font-normal text-faint">{rows.length} waiting for you</span>
            </h2>
            <PlainButton
              variant="ghost"
              disabled={busy !== null}
              onClick={() => void move(rows.map((q) => q.id), "tracked")}
            >
              {busy === "all" ? "Adding…" : "Track all"}
            </PlainButton>
          </div>
          <p className="text-[13px] text-sub">
            Meelu found these questions in your website and your Search Console data. Meelu only asks AI tools the
            questions you approve, and it never suggests a question you discard again.
          </p>
          <ul className="flex flex-col divide-y divide-edge">
            {rows.map((q) => (
              <li key={q.id} className="flex flex-wrap items-center gap-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <div className="text-[13.5px] font-medium text-ink">{q.text}</div>
                  {q.reason && <div className="text-xs text-faint">{q.reason}</div>}
                </div>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    disabled={busy !== null}
                    onClick={() => void move([q.id], "tracked")}
                    className="inline-flex min-h-9 cursor-pointer items-center gap-1.5 rounded-[10px] bg-accent px-3 text-[13px] font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
                  >
                    {busy === q.id ? <Loader2 size={13} className="animate-spin" aria-hidden /> : <Check size={13} aria-hidden />}
                    Track
                  </button>
                  <button
                    type="button"
                    disabled={busy !== null}
                    onClick={() => void move([q.id], "discarded")}
                    className="inline-flex min-h-9 cursor-pointer items-center gap-1.5 rounded-[10px] border border-edge2 px-3 text-[13px] font-semibold text-sub hover:bg-panel2 disabled:opacity-60"
                  >
                    <X size={13} aria-hidden />
                    Discard
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      {error && <p className="text-sm text-bad">{error}</p>}
      {gone.length > 0 && (
        <details className="text-[13px] text-sub">
          <summary className="cursor-pointer font-semibold">Discarded questions ({gone.length})</summary>
          <ul className="mt-2 flex flex-col divide-y divide-edge">
            {gone.map((q) => (
              <li key={q.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="min-w-0 flex-1 text-faint">{q.text}</span>
                <button
                  type="button"
                  disabled={busy !== null}
                  onClick={() => void move([q.id], "suggested")}
                  className="cursor-pointer font-semibold text-accent-hi disabled:opacity-60"
                >
                  Restore
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
