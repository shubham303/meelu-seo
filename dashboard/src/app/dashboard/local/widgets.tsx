"use client";

import { useState } from "react";
import { ChevronLeft, ChevronRight, Loader2, Radar, Sparkles } from "lucide-react";
import { Badge, Button, IconButton } from "@/components/ui";
import { api } from "@/lib/use-api";
import { useIsApp } from "@/lib/use-app-mode";
import type { LocalImportance, LocalScan, LocalScanStart } from "@/lib/types";
import type { PromptChip } from "@/features/prompt-chips/lib";
import { SUGGEST_SEARCHES } from "@/features/prompt-chips/local";
import { cn } from "@/lib/utils";
import { useAgentTasks } from "../agent-tasks";
import { useLocalDesk } from "./local-context";
import {
  IMPORTANCE_TONE,
  LOCAL_ASK,
  LOCAL_SETUP,
  RANK_LEGEND,
  formatCost,
  isScanActive,
  isScanRecent,
  locationDraft,
  rankBucket,
  scanCostUsd,
} from "./lib";

export function Pager({
  page,
  pageSize,
  total,
  onPage,
}: {
  page: number;
  pageSize: number;
  total: number;
  onPage: (page: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  const first = (page - 1) * pageSize + 1;
  const last = Math.min(page * pageSize, total);
  return (
    <div className="flex items-center justify-end gap-2 border-t border-edge px-4 py-2.5 text-xs text-sub">
      <span className="tabular-nums">
        {first}–{last} of {total}
      </span>
      <IconButton
        aria-label="Previous page"
        disabled={page <= 1}
        className="disabled:pointer-events-none disabled:opacity-40"
        onClick={() => onPage(page - 1)}
      >
        <ChevronLeft size={14} />
      </IconButton>
      <span className="tabular-nums">
        {page} / {pages}
      </span>
      <IconButton
        aria-label="Next page"
        disabled={page >= pages}
        className="disabled:pointer-events-none disabled:opacity-40"
        onClick={() => onPage(page + 1)}
      >
        <ChevronRight size={14} />
      </IconButton>
    </div>
  );
}

export function useClientPage<T>(rows: T[], pageSize: number) {
  const [page, setPage] = useState(1);
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  const current = Math.min(page, pages);
  return {
    page: current,
    setPage,
    shown: rows.slice((current - 1) * pageSize, current * pageSize),
    pager: <Pager page={current} pageSize={pageSize} total={rows.length} onPage={setPage} />,
  };
}

export function ImportanceBadge({ importance }: { importance?: LocalImportance | null }) {
  if (!importance) return <span className="text-xs text-faint">—</span>;
  return <Badge tone={IMPORTANCE_TONE[importance]}>{importance}</Badge>;
}

export function LocalTaskCards({
  title,
  chips,
  onRan,
}: {
  title: string;
  chips: PromptChip[];
  onRan?: () => void;
}) {
  const isApp = useIsApp();
  const { launchTask } = useAgentTasks();
  const { location } = useLocalDesk();
  if (!isApp) return null;

  const launch = (chip: PromptChip) => {
    const setup = chip === SUGGEST_SEARCHES;
    launchTask({
      title: `Local SEO — ${chip.label}`,
      endpoint: setup ? LOCAL_SETUP : LOCAL_ASK,
      emptyHint: chip.blurb ?? chip.label,
      suggestions: setup ? undefined : chips.filter((c) => c !== SUGGEST_SEARCHES),
      draft: locationDraft(location),
      autoStart: chip.prompt,
      onCreated: onRan,
      onWrote: onRan,
    });
  };

  return (
    <section className="mt-6">
      <h2 className="mb-2 text-xs font-medium uppercase tracking-wide text-sub">{title}</h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {chips.map((chip) => (
          <button
            key={chip.label}
            type="button"
            onClick={() => launch(chip)}
            className="group flex min-h-24 flex-col gap-1.5 rounded-2xl border border-edge bg-panel p-4 text-left transition hover:border-accent/40 hover:bg-accent-soft/40"
          >
            <span className="flex items-center gap-2 text-sm font-medium text-ink">
              <Sparkles size={14} className="text-accent" />
              {chip.label}
            </span>
            {chip.blurb && <span className="text-xs leading-relaxed text-sub">{chip.blurb}</span>}
          </button>
        ))}
      </div>
    </section>
  );
}

export function RankLegend() {
  return (
    <div className="flex flex-wrap items-center gap-3 text-xs text-sub">
      {RANK_LEGEND.map((b) => (
        <span key={b.label} className="inline-flex items-center gap-1.5">
          <span className={cn("h-3 w-3 rounded-sm border", b.className)} />
          {b.label}
        </span>
      ))}
    </div>
  );
}

export function ScanThumb({ scan, size = "h-9 w-9" }: { scan: LocalScan; size?: string }) {
  if (scan.ownRanks.length !== scan.grid * scan.grid) {
    return <span className={cn("inline-block rounded bg-panel2", size)} aria-hidden />;
  }
  return (
    <span
      className={cn("inline-grid gap-px", size)}
      style={{ gridTemplateColumns: `repeat(${scan.grid}, minmax(0, 1fr))` }}
      aria-label="Map ranking thumbnail"
    >
      {scan.ownRanks.map((rank, i) => (
        <span key={i} className={cn("block rounded-[1px] border", rankBucket(rank).className)} />
      ))}
    </span>
  );
}

export function ScanButton({
  locationId,
  keywordId,
  grid,
  latest,
  onStarted,
  size = "sm",
}: {
  locationId: string;
  keywordId: string;
  grid: number;
  latest?: LocalScan | null;
  onStarted: (start: LocalScanStart) => void;
  size?: "sm" | "md";
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const running = isScanActive(latest);
  const fresh = isScanRecent(latest);
  const cost = formatCost(scanCostUsd(grid));

  const start = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await api<LocalScanStart>("/api/v1/local/scans", {
        method: "POST",
        body: { locationId, keywordId, ...(fresh ? { skipCache: true } : {}) },
      });
      onStarted(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The scan did not start.");
    } finally {
      setBusy(false);
    }
  };

  if (running) {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs text-sub">
        <Loader2 size={13} className="animate-spin" />
        {latest?.status === "queued" ? "Queued" : "Scanning"}
      </span>
    );
  }

  return (
    <span className="inline-flex flex-col items-end gap-1">
      <Button
        size={size}
        variant="outline"
        disabled={busy}
        onClick={() => void start()}
        title={fresh ? "Skips the 15-day cache and pays for every point again." : undefined}
      >
        <Radar size={13} /> {busy ? "Starting…" : fresh ? `Scan fresh · ${cost}` : `Scan · ${cost}`}
      </Button>
      {error && <span className="max-w-64 text-right text-xs text-bad">{error}</span>}
    </span>
  );
}
