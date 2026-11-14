"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Badge, Card, Spinner } from "@/components/ui";
import { api, useApi, useCurrentSite } from "@/lib/use-api";

export type GoogleSource = "search-console" | "analytics";

export interface GoogleSourceStatus {
  source: GoogleSource;
  name: string;
  connected: boolean;
  status: string | null;
  connectionId: string | null;
  label: string | null;
  property: string | null;
}

interface SyncJob {
  id: string;
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  trigger: string;
  property: string | null;
  startedAt: string | null;
  finishedAt: string | null;
  daysTotal: number;
  daysDone: number;
  rowsStored: number;
  pagesInspected?: number;
  error: string | null;
}

interface SyncJobs {
  latest: SyncJob | null;
  active: SyncJob | null;
}

const SOURCES_PATH = "/api/v1/site/google";
const SOURCE_POLL_MS = 3000;
const SYNC_POLL_MS = 4000;

export function isWaitingForSignIn(source: GoogleSourceStatus | null): boolean {
  return !!source && !source.connected && (source.status === "INITIATED" || source.status === "INITIALIZING");
}

function messageOf(e: unknown, fallback: string): string {
  return e instanceof Error ? e.message : fallback;
}

export function useGoogleSources() {
  const site = useCurrentSite();
  const { data, error, refresh } = useApi<{ sources: GoogleSourceStatus[] }>(site ? SOURCES_PATH : null);
  const sources = data?.sources ?? null;
  const waiting = (sources ?? []).some(isWaitingForSignIn);

  useEffect(() => {
    const onFocus = () => void refresh();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refresh]);

  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(() => void refresh(), SOURCE_POLL_MS);
    return () => clearInterval(timer);
  }, [waiting, refresh]);

  const find = useCallback(
    (source: GoogleSource) => sources?.find((s) => s.source === source) ?? null,
    [sources],
  );

  return { sources, error, refresh, find };
}

export async function openGoogleSignIn(source: GoogleSource): Promise<void> {
  const link = await api<{ url: string }>(`${SOURCES_PATH}/${source}/connect`, { method: "POST" });
  window.open(link.url, "_blank", "noopener");
}

export async function disconnectGoogle(source: GoogleSource): Promise<void> {
  await api(`${SOURCES_PATH}/${source}`, { method: "DELETE" });
}

export function useSyncJobs(base: string, onSettled: () => void) {
  const site = useCurrentSite();
  const { data, refresh } = useApi<SyncJobs>(site ? `${base}/sync-jobs` : null);
  const active = data?.active ?? null;
  const latest = data?.latest ?? null;
  const activeId = active?.id ?? null;
  const [starting, setStarting] = useState(false);
  const [stoppingId, setStoppingId] = useState<string | null>(null);
  const [failure, setFailure] = useState<{ site: string | null; message: string } | null>(null);
  const settled = useRef(onSettled);
  const previousActive = useRef<string | null>(null);

  useEffect(() => {
    settled.current = onSettled;
  }, [onSettled]);

  useEffect(() => {
    if (previousActive.current && previousActive.current !== activeId) settled.current();
    previousActive.current = activeId;
  }, [activeId]);

  useEffect(() => {
    if (!activeId) return;
    const timer = setInterval(() => void refresh(), SYNC_POLL_MS);
    return () => clearInterval(timer);
  }, [activeId, refresh]);

  const start = useCallback(async () => {
    setFailure(null);
    setStarting(true);
    try {
      await api(`${base}/sync-jobs`, { method: "POST", body: { trigger: "user" } });
    } catch (e) {
      const message = messageOf(e, "Could not start the sync");
      setFailure({
        site,
        message: message === "Request failed (409)" ? "A sync is already running for this website." : message,
      });
    }
    await refresh();
    setStarting(false);
  }, [base, refresh, site]);

  const stop = useCallback(async () => {
    if (!activeId) return;
    setFailure(null);
    setStoppingId(activeId);
    try {
      await api(`${base}/sync-jobs/${activeId}`, { method: "PATCH", body: { status: "cancelled" } });
    } catch (e) {
      setStoppingId(null);
      setFailure({ site, message: messageOf(e, "Could not stop the sync") });
    }
    await refresh();
  }, [activeId, base, refresh, site]);

  return {
    active,
    latest,
    loaded: data !== null,
    starting,
    stopping: activeId !== null && stoppingId === activeId,
    error: failure && failure.site === site ? failure.message : null,
    start,
    stop,
    refresh,
  };
}

function progressLabel(job: SyncJob, noun: string): string {
  if (job.status === "queued") return `Waiting for the sync to start…`;
  const rows = job.rowsStored > 0 ? ` · ${job.rowsStored.toLocaleString("en-US")} rows` : "";
  if (job.daysTotal > 0 && job.daysDone >= job.daysTotal && job.pagesInspected !== undefined) {
    return `Checking index status — ${job.pagesInspected} pages inspected`;
  }
  if (job.daysTotal > 0) return `Importing ${noun} — day ${job.daysDone} of ${job.daysTotal}${rows}`;
  return `Importing ${noun}…`;
}

export function SyncProgress({ sync, noun }: { sync: ReturnType<typeof useSyncJobs>; noun: string }) {
  const job = sync.active;
  if (!job) return null;
  const total = job.daysTotal;
  const done = Math.min(job.daysDone, total);
  const measured = job.status === "running" && total > 0;
  return (
    <div className="flex items-center gap-3">
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-panel2">
        <div
          className={`h-full rounded-full bg-accent transition-[width] duration-500 ${measured ? "" : "animate-pulse"}`}
          style={{ width: measured ? `${Math.max(2, (done / total) * 100)}%` : "100%" }}
        />
      </div>
      <span className="shrink-0 text-xs text-sub">{progressLabel(job, noun)}</span>
      <button
        type="button"
        className="shrink-0 cursor-pointer text-xs text-sub underline-offset-2 hover:text-ink hover:underline disabled:opacity-50"
        onClick={() => void sync.stop()}
        disabled={sync.stopping}
      >
        {sync.stopping ? "Stopping…" : "Stop sync"}
      </button>
    </div>
  );
}

export function SyncStatus({ sync }: { sync: ReturnType<typeof useSyncJobs> }) {
  const failed = !sync.active && sync.latest?.status === "failed" ? sync.latest.error : null;
  const message = sync.error ?? failed;
  if (!message) return null;
  return <Card className="border-bad/40 bg-bad/5 p-3 text-sm">{message}</Card>;
}

export function PickerShell({
  title,
  hint,
  loading,
  error,
  onCancel,
  children,
}: {
  title: string;
  hint: string;
  loading: boolean;
  error: string | null;
  onCancel?: () => void;
  children: ReactNode;
}) {
  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-ink">{title}</p>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="cursor-pointer text-xs text-sub hover:text-ink"
          >
            Cancel
          </button>
        )}
      </div>
      <p className="mt-1 text-sm text-sub">{hint}</p>
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
      {loading ? <Spinner /> : <div className="mt-3 flex flex-col gap-2">{children}</div>}
    </Card>
  );
}

export function PropertyOption({
  label,
  detail,
  badge,
  disabled,
  onPick,
}: {
  label: string;
  detail?: string;
  badge: string;
  disabled: boolean;
  onPick: () => void;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onPick}
      className="flex cursor-pointer items-center justify-between rounded-lg border border-edge2 px-3 py-2 text-left text-sm text-ink transition-colors hover:bg-panel2 disabled:opacity-50"
    >
      <span>
        {label}
        {detail && <span className="ml-2 text-xs text-faint">{detail}</span>}
      </span>
      <Badge>{badge}</Badge>
    </button>
  );
}
