"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { ChevronRight, History } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Chip, Evidence, FilterChip, Page } from "@/components/page";
import { Badge, Button, EmptyState, Input, Select, Spinner, type BadgeTone } from "@/components/ui";
import {
  foundNothing,
  isActiveRun,
  skipSentence,
  useAgentRuns,
  useSiteDesks,
  type AgentRun,
  type AgentRunStatus,
  type AgentRunSummary,
} from "@/components/agents";
import { stepLine } from "@/components/agent/tool-labels";
import { DESK_COLOR, DESK_LABEL, type DeskId } from "@/components/desks";
import { usePlan } from "@/features/plan/plan";
import { apiPaged, useApi, usePagedApi } from "@/lib/use-api";
import { cn, formatRelative } from "@/lib/utils";
import { useAgentTasks } from "../agent-tasks";
import { DAY_MS, firstSentence, plural } from "../_home/lib";

const PAGE_SIZE = 50;
const ACTIVE_POLL_MS = 5000;
const IDLE_POLL_MS = 30000;

type Outcome = "all" | "done" | "skipped" | "failed";
type Range = "7" | "30" | "90" | "all" | "custom";

const OUTCOMES: { id: Outcome; label: string; statuses: AgentRunStatus[] }[] = [
  { id: "all", label: "Everything", statuses: ["done", "skipped", "failed"] },
  { id: "done", label: "With findings", statuses: ["done"] },
  { id: "skipped", label: "Found nothing or skipped", statuses: ["skipped"] },
  { id: "failed", label: "Failed", statuses: ["failed"] },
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
  if (run.status === "queued") return { label: "Waiting", tone: "neutral" };
  if (run.status === "done") return { label: "Done", tone: "good" };
  if (run.status === "failed") return { label: "Failed", tone: "bad" };
  if (foundNothing(run)) return { label: "Found nothing", tone: "neutral" };
  return { label: "Skipped", tone: "warn" };
}

function runLine(run: AgentRun): string {
  if (run.status === "running") return `${stepLine(run.step)}…`;
  if (run.status === "queued") return "Waiting for its turn, and it will start on its own.";
  if (run.status === "done") return run.summary ? firstSentence(run.summary) : "The agent finished without a summary.";
  if (run.status === "skipped") return skipSentence(run.skipReason);
  return `The run stopped with an error: ${run.error || "Meelu did not get a reason."}`;
}

function useRunHistory(query: string) {
  const first = usePagedApi<AgentRun>(`/api/v1/site/agent-runs?${query}&limit=${PAGE_SIZE}&offset=0`);
  const [more, setMore] = useState<{ query: string; runs: AgentRun[]; hasNext: boolean | null }>({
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
      const page = await apiPaged<AgentRun>(`/api/v1/site/agent-runs?${query}&limit=${PAGE_SIZE}&offset=${offset}`);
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

export default function AgentActivityPage() {
  const [now] = useState(() => Date.now());
  const { free } = usePlan();
  const { openRun } = useAgentTasks();
  const desks = useSiteDesks();
  const [outcome, setOutcome] = useState<Outcome>("all");
  const [range, setRange] = useState<Range>("30");
  const [desk, setDesk] = useState<DeskId | "all">("all");
  const [agent, setAgent] = useState<string>("all");
  const [from, setFrom] = useState(() => dayInput(now - 6 * DAY_MS));
  const [to, setTo] = useState(() => dayInput(now));

  const deskOptions = useMemo(
    () => (desks.data ?? []).filter((d) => d.agents.length > 0).map((d) => d.desk),
    [desks.data],
  );
  const agentOptions = useMemo(
    () =>
      [...desks.agents.values()]
        .filter((a) => desk === "all" || a.desk === desk)
        .sort((a, b) => a.name.localeCompare(b.name)),
    [desks.agents, desk],
  );

  const bounds = rangeBounds(range, from, to, now);
  const scope = new URLSearchParams();
  if (desk !== "all") scope.append("desk", desk);
  if (agent !== "all") scope.append("agent", agent);
  if (bounds.after) scope.append("createdAfter", bounds.after);
  if (bounds.before) scope.append("createdBefore", bounds.before);
  const scopeQuery = scope.toString();
  const historyQuery = new URLSearchParams(scope);
  for (const s of OUTCOMES.find((o) => o.id === outcome)!.statuses) historyQuery.append("status", s);

  const history = useRunHistory(historyQuery.toString());
  const summary = useApi<AgentRunSummary>(`/api/v1/site/agent-runs/summary?${scopeQuery}`);
  const active = useAgentRuns(100, ["queued", "running"]);

  const activeCount = active.data?.length ?? 0;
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

  const nameOf = (key: string) => desks.agents.get(key)?.name ?? key.replace(/[-_]+/g, " ");
  const deskOf = (key: string) => desks.agents.get(key)?.desk ?? null;

  const showNow = outcome === "all" && range !== "custom";
  const nowRuns = showNow
    ? (active.data ?? [])
        .filter(isActiveRun)
        .filter((r) => agent === "all" || r.agentKey === agent)
        .filter((r) => desk === "all" || deskOf(r.agentKey) === desk)
        .sort((a, b) => (a.status === b.status ? 0 : a.status === "running" ? -1 : 1))
    : [];

  const groups = useMemo(() => {
    const byDay = new Map<number, AgentRun[]>();
    for (const r of history.runs ?? []) {
      if (isActiveRun(r)) continue;
      const day = startOfDay(new Date(r.createdAt).getTime());
      const list = byDay.get(day) ?? [];
      list.push(r);
      byDay.set(day, list);
    }
    return [...byDay.entries()].sort((a, b) => b[0] - a[0]);
  }, [history.runs]);

  const filtered = outcome !== "all" || desk !== "all" || agent !== "all";
  const counts = summary.data;

  const row = (r: AgentRun) => {
    const d = deskOf(r.agentKey);
    const badge = statusBadge(r);
    const live = r.status === "running";
    const time = isActiveRun(r)
      ? live
        ? `Started ${formatRelative(r.startedAt ?? r.createdAt)}`
        : `Queued ${formatRelative(r.createdAt)}`
      : clockTime(r.startedAt ?? r.createdAt);
    return (
      <button
        key={r.id}
        type="button"
        onClick={() => openRun(r.id)}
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
        <ChevronRight size={15} className="shrink-0 text-faint" aria-hidden />
      </button>
    );
  };

  const heading = (label: string) => (
    <div className="sticky top-0 z-10 -mx-1 bg-bg/95 px-1 py-2 text-xs font-bold uppercase tracking-[.04em] text-faint backdrop-blur">
      {label}
    </div>
  );

  const emptyHint = filtered
    ? "No runs match these filters. Try a longer date range, another desk or another agent."
    : free
      ? "On the Free plan, the site check runs on its own after each page check, and every run shows up here. The other agents run on a paid plan."
      : "Each agent runs on its own schedule, and every run will show up here with what it found.";

  return (
    <PageEnter>
      <Page
        title="Agent activity"
        subtitle="Every run your agents made on this website, newest first. Open a run to see what the agent looked at and what it found."
        actions={
          <Link href="/dashboard/settings?tab=desks" className="text-[13px] font-semibold text-accent-hi">
            Choose which agents run
          </Link>
        }
      >
        <div className="flex flex-col gap-3">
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
              {deskOptions.map((d) => (
                <option key={d} value={d}>
                  {DESK_LABEL[d]}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Agent"
              value={agent}
              onChange={(e) => setAgent(e.target.value)}
              className="w-auto min-h-9"
            >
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
            <Evidence value={counts.skipped.toLocaleString("en-US")} label="found nothing or skipped" />
            <Evidence value={counts.failed.toLocaleString("en-US")} label="failed" />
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

        {history.loading && !history.runs ? (
          <Spinner />
        ) : history.error && !history.runs ? (
          <p className="text-sm text-bad">{history.error}</p>
        ) : groups.length === 0 ? (
          nowRuns.length === 0 ? (
            <EmptyState
              icon={History}
              title={filtered || range !== "all" ? "No runs in this period" : "Your agents have not run yet"}
              hint={emptyHint}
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
      </Page>
    </PageEnter>
  );
}
