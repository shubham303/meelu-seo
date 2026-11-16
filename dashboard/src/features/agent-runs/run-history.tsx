"use client";

import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ChevronRight, History } from "lucide-react";
import { Chip, Evidence, FilterChip } from "@/components/page";
import { Badge, Button, EmptyState, Input, Select, Spinner, type BadgeTone } from "@/components/ui";
import { StopRunButton } from "@/features/agent-runs/stop-run";
import {
  canStopRun,
  foundNothing,
  isActiveRun,
  isWaitingRun,
  skipSentence,
  waitingSentence,
  type AgentRun,
  type AgentRunStatus,
  type AgentRunSummary,
} from "@/components/agents";
import { stepLine } from "@/components/agent/tool-labels";
import { DESK_COLOR, DESK_LABEL, type DeskId } from "@/components/desks";
import { apiPaged, useApi, usePagedApi } from "@/lib/use-api";
import { cn, formatRelative } from "@/lib/utils";
import { DAY_MS, firstSentence, plural } from "@/app/dashboard/_home/lib";

const PAGE_SIZE = 50;
const ACTIVE_POLL_MS = 5000;
const IDLE_POLL_MS = 30000;

type Outcome = "all" | "waiting" | "done" | "skipped" | "failed" | "stopped";
type Range = "7" | "30" | "90" | "all" | "custom";

const OUTCOMES: { id: Outcome; label: string; statuses: AgentRunStatus[] }[] = [
  { id: "all", label: "Everything", statuses: ["done", "skipped", "failed", "stopped"] },
  { id: "waiting", label: "Waiting", statuses: ["waiting"] },
  { id: "done", label: "With findings", statuses: ["done"] },
  { id: "skipped", label: "Found nothing or skipped", statuses: ["skipped"] },
  { id: "failed", label: "Failed", statuses: ["failed"] },
  { id: "stopped", label: "Stopped by you", statuses: ["stopped"] },
];

const RANGES: { id: Range; label: string }[] = [
  { id: "7", label: "Last 7 days" },
  { id: "30", label: "Last 30 days" },
  { id: "90", label: "Last 90 days" },
  { id: "all", label: "All time" },
  { id: "custom", label: "Pick dates" },
];

interface RunPagination {
  total: number;
  hasNext: boolean;
}

export interface RunHistoryAgent {
  key: string;
  name: string;
  desk: DeskId;
}

function startOfDay(ms: number): number {
  const d = new Date(ms);
  d.setHours(0, 0, 0, 0);
  return d.getTime();
}

function dayInput(ms: number): string {
  const d = new Date(ms);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function parseDay(value: string): number | null {
  const [y, m, d] = value.split("-").map(Number);
  if (!y || !m || !d) return null;
  return new Date(y, m - 1, d).getTime();
}

function rangeBounds(range: Range, from: string, to: string, now: number): { after?: string; before?: string } {
  if (range === "all") return {};
  if (range === "custom") {
    const start = parseDay(from);
    const end = parseDay(to);
    return {
      after: start === null ? undefined : new Date(start).toISOString(),
      before: end === null ? undefined : new Date(end + DAY_MS).toISOString(),
    };
  }
  const days = Number(range);
  return { after: new Date(startOfDay(now) - (days - 1) * DAY_MS).toISOString() };
}

function dayHeading(dayStart: number, now: number): string {
  const today = startOfDay(now);
  if (dayStart === today) return "Today";
  if (dayStart === startOfDay(today - DAY_MS / 2)) return "Yesterday";
  const d = new Date(dayStart);
  const sameYear = d.getFullYear() === new Date(now).getFullYear();
  return d.toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    ...(sameYear ? {} : { year: "numeric" }),
  });
}

function clockTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}

function statusBadge(run: AgentRun): { label: string; tone: BadgeTone } {
  if (run.status === "running") return { label: "Running", tone: "accent" };
  if (run.status === "queued") return { label: "Up next", tone: "neutral" };
  if (run.status === "waiting") return { label: "Waiting", tone: "warn" };
  if (run.status === "done") return { label: "Done", tone: "good" };
  if (run.status === "failed") return { label: "Failed", tone: "bad" };
  if (run.status === "stopped") return { label: "Stopped by you", tone: "neutral" };
  if (foundNothing(run)) return { label: "Found nothing", tone: "neutral" };
  return { label: "Skipped", tone: "neutral" };
}

function runLine(run: AgentRun): string {
  if (run.status === "running") return `${stepLine(run.step)}…`;
  if (run.status === "queued") return "Up next, and it will start on its own.";
  if (run.status === "waiting") return waitingSentence(run.skipReason);
  if (run.status === "done") return run.summary ? firstSentence(run.summary) : "The agent finished without a summary.";
  if (run.status === "skipped") return skipSentence(run.skipReason);
  if (run.status === "stopped") return "You stopped this run.";
  return `The run stopped with an error: ${run.error || "Meelu did not get a reason."}`;
}

function joinQuery(...parts: string[]): string {
  return parts.filter(Boolean).join("&");
}

function useRunHistory<R extends AgentRun>(listPath: string, query: string) {
  const first = usePagedApi<R>(`${listPath}?${joinQuery(query, `limit=${PAGE_SIZE}&offset=0`)}`);
  const [more, setMore] = useState<{ query: string; runs: R[]; hasNext: boolean | null }>({
    query,
    runs: [],
    hasNext: null,
  });
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState<string | null>(null);
  if (more.query !== query) {
    setMore({ query, runs: [], hasNext: null });
    setMoreError(null);
  }

  const firstPage = first.data?.data ?? null;
  const firstPagination = first.data?.pagination as unknown as RunPagination | undefined;
  const runs = useMemo(() => {
    if (!firstPage) return null;
    const seen = new Set<string>();
    return [...firstPage, ...more.runs].filter((r) => {
      if (seen.has(r.id)) return false;
      seen.add(r.id);
      return true;
    });
  }, [firstPage, more.runs]);
  const hasNext = more.hasNext ?? firstPagination?.hasNext ?? false;

  const loadMore = async () => {
    if (!firstPage || loadingMore) return;
    setLoadingMore(true);
    setMoreError(null);
    try {
      const offset = firstPage.length + more.runs.length;
      const page = await apiPaged<R>(`${listPath}?${joinQuery(query, `limit=${PAGE_SIZE}&offset=${offset}`)}`);
      const pagination = page.pagination as unknown as RunPagination;
      setMore((prev) =>
        prev.query === query ? { query, runs: [...prev.runs, ...page.data], hasNext: pagination.hasNext } : prev,
      );
    } catch (e) {
      setMoreError(e instanceof Error ? e.message : "Meelu could not load older runs.");
    } finally {
      setLoadingMore(false);
    }
  };

  return {
    runs,
    loading: first.loading,
    error: first.error,
    refresh: first.refresh,
    hasNext,
    loadMore,
    loadingMore,
    moreError,
  };
}

export function RunHistory<R extends AgentRun>({
  listPath,
  summaryPath,
  scope = "",
  agents,
  desks,
  onOpen,
  rowDetail,
  toolbar,
  refreshKey = 0,
  emptyTitle,
  emptyHint,
}: {
  listPath: string;
  summaryPath: string;
  scope?: string;
  agents: Map<string, RunHistoryAgent>;
  desks: DeskId[];
  onOpen: (run: R) => void;
  rowDetail?: (run: R) => ReactNode;
  toolbar?: ReactNode;
  refreshKey?: number;
  emptyTitle: string;
  emptyHint: string;
}) {
  const [now] = useState(() => Date.now());
  const [outcome, setOutcome] = useState<Outcome>("all");
  const [range, setRange] = useState<Range>("30");
  const [desk, setDesk] = useState<DeskId | "all">("all");
  const [agent, setAgent] = useState<string>("all");
  const [from, setFrom] = useState(() => dayInput(now - 6 * DAY_MS));
  const [to, setTo] = useState(() => dayInput(now));

  const agentOptions = useMemo(
    () =>
      [...agents.values()]
        .filter((a) => desk === "all" || a.desk === desk)
        .sort((a, b) => a.name.localeCompare(b.name)),
    [agents, desk],
  );

  const bounds = rangeBounds(range, from, to, now);
  const filters = new URLSearchParams();
  if (desk !== "all") filters.append("desk", desk);
  if (agent !== "all") filters.append("agent", agent);
  if (bounds.after) filters.append("createdAfter", bounds.after);
  if (bounds.before) filters.append("createdBefore", bounds.before);
  const scopeQuery = joinQuery(scope, filters.toString());
  const statuses = new URLSearchParams();
  for (const s of OUTCOMES.find((o) => o.id === outcome)!.statuses) statuses.append("status", s);

  const history = useRunHistory<R>(listPath, joinQuery(scopeQuery, statuses.toString()));
  const summary = useApi<AgentRunSummary>(`${summaryPath}?${scopeQuery}`);
  const active = useApi<R[]>(
    `${listPath}?${joinQuery(scope, "status=queued&status=running&status=waiting&limit=100")}`,
  );

  const activeCount = (active.data ?? []).filter(isActiveRun).length;
  const refreshActive = active.refresh;
  const refreshHistory = history.refresh;
  const refreshSummary = summary.refresh;
  const lastActive = useRef(activeCount);
  useEffect(() => {
    if (activeCount < lastActive.current) {
      void refreshHistory();
      void refreshSummary();
    }
    lastActive.current = activeCount;
  }, [activeCount, refreshHistory, refreshSummary]);
  useEffect(() => {
    const timer = setInterval(() => void refreshActive(), activeCount > 0 ? ACTIVE_POLL_MS : IDLE_POLL_MS);
    return () => clearInterval(timer);
  }, [activeCount, refreshActive]);
  const lastRefreshKey = useRef(refreshKey);
  useEffect(() => {
    if (refreshKey === lastRefreshKey.current) return;
    lastRefreshKey.current = refreshKey;
    void refreshActive();
    void refreshSummary();
  }, [refreshKey, refreshActive, refreshSummary]);

  const nameOf = (key: string) => agents.get(key)?.name ?? key.replace(/[-_]+/g, " ");
  const deskOf = (key: string) => agents.get(key)?.desk ?? null;

  const showNow = outcome === "all" && range !== "custom";
  const showWaiting = outcome === "waiting" || showNow;
  const inScope = (r: R) =>
    (agent === "all" || r.agentKey === agent) && (desk === "all" || deskOf(r.agentKey) === desk);
  const nowRuns = showNow
    ? (active.data ?? [])
        .filter(isActiveRun)
        .filter(inScope)
        .sort((a, b) => (a.status === b.status ? 0 : a.status === "running" ? -1 : 1))
    : [];
  const waitingRuns = showWaiting ? (active.data ?? []).filter(isWaitingRun).filter(inScope) : [];

  const groups = useMemo(() => {
    const byDay = new Map<number, R[]>();
    for (const r of history.runs ?? []) {
      if (isActiveRun(r) || isWaitingRun(r)) continue;
      const day = startOfDay(new Date(r.createdAt).getTime());
      const list = byDay.get(day) ?? [];
      list.push(r);
      byDay.set(day, list);
    }
    return [...byDay.entries()].sort((a, b) => b[0] - a[0]);
  }, [history.runs]);

  const filtered = outcome !== "all" || desk !== "all" || agent !== "all" || scope !== "";
  const counts = summary.data;

  const row = (r: R) => {
    const d = deskOf(r.agentKey);
    const badge = statusBadge(r);
    const live = r.status === "running";
    const time = isWaitingRun(r)
      ? `Since ${formatRelative(r.finishedAt ?? r.createdAt)}`
      : isActiveRun(r)
        ? live
          ? `Started ${formatRelative(r.startedAt ?? r.createdAt)}`
          : `Queued ${formatRelative(r.createdAt)}`
        : clockTime(r.startedAt ?? r.createdAt);
    const detail = rowDetail?.(r);
    return (
      <div
        key={r.id}
        role="button"
        tabIndex={0}
        onClick={() => onOpen(r)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            onOpen(r);
          }
        }}
        className="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors first:rounded-t-[14px] last:rounded-b-[14px] hover:bg-panel2/60 cursor-pointer"
      >
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-2">
            <span className="truncate text-sm font-semibold text-ink">{nameOf(r.agentKey)}</span>
            {d && (
              <Chip>
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: DESK_COLOR[d] }} aria-hidden />
                {DESK_LABEL[d]}
              </Chip>
            )}
            <Badge tone={badge.tone}>{badge.label}</Badge>
          </span>
          {detail && <span className="mt-0.5 block truncate text-xs text-faint">{detail}</span>}
          <span
            className={cn(
              "mt-0.5 block truncate text-[13px]",
              live ? "text-accent-hi" : r.status === "failed" ? "text-bad" : "text-sub",
            )}
          >
            {runLine(r)}
          </span>
        </span>
        <span className="shrink-0 text-xs text-faint">{time}</span>
        {canStopRun(r) && (
          <StopRunButton
            path={`${listPath}/${encodeURIComponent(r.id)}/stop`}
            onStopped={() => {
              void refreshActive();
              void refreshHistory();
              void refreshSummary();
            }}
          />
        )}
        <ChevronRight size={15} className="shrink-0 text-faint" aria-hidden />
      </div>
    );
  };

  const heading = (label: string) => (
    <div className="sticky top-0 z-10 -mx-1 bg-bg/95 px-1 py-2 text-xs font-bold uppercase tracking-[.04em] text-faint backdrop-blur">
      {label}
    </div>
  );

  return (
    <>
      <div className="flex flex-col gap-3">
        {toolbar}
        <div className="flex flex-wrap items-center gap-2">
          {RANGES.map((r) => (
            <FilterChip key={r.id} active={range === r.id} onClick={() => setRange(r.id)}>
              {r.label}
            </FilterChip>
          ))}
        </div>
        {range === "custom" && (
          <div className="flex flex-wrap items-center gap-2 text-sm text-sub">
            <label className="flex items-center gap-2">
              From
              <Input type="date" value={from} max={to} onChange={(e) => setFrom(e.target.value)} className="w-auto" />
            </label>
            <label className="flex items-center gap-2">
              to
              <Input type="date" value={to} min={from} onChange={(e) => setTo(e.target.value)} className="w-auto" />
            </label>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-2">
          {OUTCOMES.map((o) => (
            <FilterChip key={o.id} active={outcome === o.id} onClick={() => setOutcome(o.id)}>
              {o.label}
            </FilterChip>
          ))}
          <Select
            aria-label="Desk"
            value={desk}
            onChange={(e) => {
              const next = e.target.value as DeskId | "all";
              setDesk(next);
              if (next !== "all" && agent !== "all" && deskOf(agent) !== next) setAgent("all");
            }}
            className="w-auto min-h-9"
          >
            <option value="all">All desks</option>
            {desks.map((d) => (
              <option key={d} value={d}>
                {DESK_LABEL[d]}
              </option>
            ))}
          </Select>
          <Select aria-label="Agent" value={agent} onChange={(e) => setAgent(e.target.value)} className="w-auto min-h-9">
            <option value="all">All agents</option>
            {agentOptions.map((a) => (
              <option key={a.key} value={a.key}>
                {a.name}
              </option>
            ))}
          </Select>
        </div>
      </div>

      {counts && counts.total > 0 && (
        <div className="flex flex-wrap gap-2.5" aria-label="Runs in this period">
          <Evidence value={counts.total.toLocaleString("en-US")} label={counts.total === 1 ? "run" : "runs"} />
          <Evidence value={counts.done.toLocaleString("en-US")} label="with findings" />
          {counts.waiting > 0 && <Evidence value={counts.waiting.toLocaleString("en-US")} label="waiting" />}
          <Evidence value={counts.skipped.toLocaleString("en-US")} label="found nothing or skipped" />
          <Evidence value={counts.failed.toLocaleString("en-US")} label="failed" />
          {counts.stopped > 0 && <Evidence value={counts.stopped.toLocaleString("en-US")} label="stopped by you" />}
        </div>
      )}

      {nowRuns.length > 0 && (
        <section aria-label="Running now" className="flex flex-col gap-1">
          {heading("Now")}
          <div className="flex flex-col divide-y divide-panel2 rounded-[14px] border border-edge bg-panel">
            {nowRuns.map(row)}
          </div>
        </section>
      )}

      {waitingRuns.length > 0 && (
        <section aria-label="Waiting" className="flex flex-col gap-1">
          {heading("Waiting for something it needs")}
          <div className="flex flex-col divide-y divide-panel2 rounded-[14px] border border-edge bg-panel">
            {waitingRuns.map(row)}
          </div>
        </section>
      )}

      {history.loading && !history.runs ? (
        <Spinner />
      ) : history.error && !history.runs ? (
        <p className="text-sm text-bad">{history.error}</p>
      ) : groups.length === 0 ? (
        nowRuns.length === 0 && waitingRuns.length === 0 ? (
          <EmptyState
            icon={History}
            title={
              outcome === "waiting"
                ? "No agent is waiting"
                : filtered || range !== "all"
                  ? "No runs in this period"
                  : emptyTitle
            }
            hint={
              outcome === "waiting"
                ? "Every agent has what it needs to run."
                : filtered
                  ? "No runs match these filters. Try a longer date range, another desk or another agent."
                  : emptyHint
            }
          />
        ) : null
      ) : (
        <div className="flex flex-col gap-4">
          {groups.map(([day, list]) => (
            <section key={day} aria-label={dayHeading(day, now)} className="flex flex-col gap-1">
              {heading(`${dayHeading(day, now)} · ${plural(list.length, "run")}`)}
              <div className="flex flex-col divide-y divide-panel2 rounded-[14px] border border-edge bg-panel">
                {list.map(row)}
              </div>
            </section>
          ))}
          {history.moreError && <p className="text-sm text-bad">{history.moreError}</p>}
          {history.hasNext ? (
            <div className="flex justify-center">
              <Button variant="outline" onClick={() => void history.loadMore()} disabled={history.loadingMore}>
                {history.loadingMore ? "Loading older runs…" : "Show older runs"}
              </Button>
            </div>
          ) : (
            <p className="text-center text-[13px] text-faint">
              {range === "all" ? "That is every run so far." : "That is every run in this period."}
            </p>
          )}
        </div>
      )}
    </>
  );
}
