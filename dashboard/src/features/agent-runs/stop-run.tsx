"use client";

import { useState } from "react";
import { Loader2, Square } from "lucide-react";
import type { AgentRun } from "@/components/agents";
import { api } from "@/lib/use-api";
import { cn } from "@/lib/utils";

export function StopRunButton({
  path,
  onStopped,
  className,
}: {
  path: string;
  onStopped?: (run: AgentRun) => void;
  className?: string;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const stop = async () => {
    setBusy(true);
    setError(null);
    try {
      onStopped?.(await api<AgentRun>(path, { method: "POST" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Meelu could not stop this run. Try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          void stop();
        }}
        disabled={busy}
        className="inline-flex min-h-8 cursor-pointer items-center gap-1.5 rounded-[9px] border border-edge2 bg-panel px-2.5 text-xs font-semibold text-bad hover:bg-bad/5 disabled:opacity-60"
      >
        {busy ? <Loader2 size={12} className="animate-spin" aria-hidden /> : <Square size={11} aria-hidden />}
        Stop
      </button>
      {error && <span className="text-xs text-bad">{error}</span>}
    </span>
  );
}
