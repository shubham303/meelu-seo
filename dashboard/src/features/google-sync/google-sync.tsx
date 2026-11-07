"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Cable, Loader2, Trash2 } from "lucide-react";
import { Badge, Button, Card, ConfirmDelete, Spinner } from "@/components/ui";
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

function isWaitingForSignIn(source: GoogleSourceStatus | null): boolean {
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

async function openGoogleSignIn(source: GoogleSource): Promise<void> {
  const link = await api<{ url: string }>(`${SOURCES_PATH}/${source}/connect`, { method: "POST" });
  window.open(link.url, "_blank", "noopener");
}

async function disconnectGoogle(source: GoogleSource): Promise<void> {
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

export function ConnectGoogleCard({
  source,
  status,
  title,
  reason,
  onStarted,
}: {
  source: GoogleSource;
  status: GoogleSourceStatus;
  title: string;
  reason: string;
  onStarted: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const waiting = isWaitingForSignIn(status);
  return (
    <Card className="border-warn/40 bg-warn/5 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-ink">{title}</p>
          <p className="mt-0.5 text-sm text-sub">
            {waiting
              ? "Finish the Google sign-in in the tab that opened. This updates on its own once Google confirms."
              : reason}
          </p>
          {error && <p className="mt-1 text-sm text-bad">{error}</p>}
        </div>
        <Button
          disabled={busy}
          variant={waiting ? "outline" : undefined}
          onClick={async () => {
            setBusy(true);
            setError(null);
            try {
              await openGoogleSignIn(source);
              onStarted();
            } catch (e) {
              setError(messageOf(e, "Could not start the Google sign-in"));
            } finally {
              setBusy(false);
            }
          }}
        >
          {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Cable size={14} />}
          {busy ? "Opening Google…" : waiting ? "Open sign-in again" : `Connect ${status.name}`}
        </Button>
      </div>
    </Card>
  );
}

export function SyncButton({
  sync,
  hasData,
  disabled,
}: {
  sync: ReturnType<typeof useSyncJobs>;
  hasData: boolean;
  disabled?: boolean;
}) {
  const running = sync.active !== null;
  const label = running ? "Syncing…" : hasData ? "Sync now" : "Import 16 months";
  return (
    <Button
      variant={hasData ? "outline" : undefined}
      disabled={disabled || running || sync.starting || !sync.loaded}
      onClick={() => void sync.start()}
    >
      {(running || sync.starting) && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
      {label}
    </Button>
  );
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

const SOURCE_BLURB: Record<GoogleSource, string> = {
  "search-console":
    "Clicks, impressions, queries and index status for this site. Meelu syncs them every day and keeps the history.",
  analytics:
    "Sessions, channels, landing pages and key events for this site. Meelu syncs them every day once you pick the property.",
};

function sourceBadge(source: GoogleSourceStatus) {
  if (source.connected) return <Badge tone="good">Connected</Badge>;
  if (isWaitingForSignIn(source)) return <Badge tone="warn">Waiting for sign-in</Badge>;
  if (source.status) return <Badge tone="bad">{source.status.toLowerCase()}</Badge>;
  return <Badge tone="neutral">Not connected</Badge>;
}

export function GoogleConnectionsSection() {
  const site = useCurrentSite();
  const google = useGoogleSources();
  const [busy, setBusy] = useState<GoogleSource | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [disconnecting, setDisconnecting] = useState<GoogleSourceStatus | null>(null);

  if (!site) return null;

  const connect = async (source: GoogleSource) => {
    setBusy(source);
    setActionError(null);
    try {
      await openGoogleSignIn(source);
      await google.refresh();
    } catch (e) {
      setActionError(messageOf(e, "Could not start the Google sign-in"));
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="mt-8">
      <h2 className="text-base font-medium text-ink mb-1">Google</h2>
      <p className="text-sm text-sub mb-4">
        Connect this website&apos;s Search Console and Google Analytics. You sign in with Google in a new
        tab through Composio, which keeps the login. Meelu only reads: it syncs the data every day on its own
        and never changes anything in your Google account.
      </p>
      {(google.error || actionError) && (
        <p className="text-sm text-bad mb-4">{actionError ?? google.error}</p>
      )}
      {!google.sources && !google.error ? (
        <Spinner />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {(google.sources ?? []).map((s) => (
            <Card key={s.source}>
              <div className="flex items-start justify-between gap-3">
                <p className="font-medium text-ink truncate">{s.name}</p>
                {sourceBadge(s)}
              </div>
              <p className="text-sm text-sub mt-2">{SOURCE_BLURB[s.source]}</p>
              {(s.label || s.property) && (
                <div className="mt-3 space-y-1">
                  {s.label && <p className="text-xs text-faint font-mono truncate">{s.label}</p>}
                  {s.property && (
                    <p className="text-xs text-faint font-mono truncate">property: {s.property}</p>
                  )}
                </div>
              )}
              <div className="flex items-center gap-2 mt-4">
                <Button
                  size="sm"
                  variant={s.connected ? "outline" : undefined}
                  disabled={busy === s.source}
                  onClick={() => void connect(s.source)}
                >
                  <Cable size={13} />{" "}
                  {busy === s.source
                    ? "Opening Google…"
                    : s.connected
                      ? "Reconnect"
                      : isWaitingForSignIn(s)
                        ? "Open sign-in again"
                        : "Connect"}
                </Button>
                {s.status && (
                  <Button size="sm" variant="ghost" onClick={() => setDisconnecting(s)}>
                    <Trash2 size={13} /> {s.connected ? "Disconnect" : "Cancel"}
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
      <ConfirmDelete
        open={disconnecting !== null}
        onClose={() => setDisconnecting(null)}
        what={disconnecting ? `the ${disconnecting.name} connection` : "connection"}
        onConfirm={async () => {
          if (!disconnecting) return;
          try {
            await disconnectGoogle(disconnecting.source);
          } catch (e) {
            setActionError(messageOf(e, "Could not disconnect"));
          }
          await google.refresh();
        }}
      />
    </section>
  );
}
