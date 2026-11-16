"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { AgentRun, AgentRunStatus } from "@/components/agents";
import { Page } from "@/components/page";
import { Button, Input, Select } from "@/components/ui";
import { api, usePagedApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

interface OffsetPagination {
  total: number;
  limit: number;
  offset: number;
  hasNext: boolean;
}

interface OffsetPage<T> {
  data: T[];
  pagination: OffsetPagination;
}

export interface AdminAgent {
  id: string;
  key: string;
  desk: string;
  name: string;
  job: string;
  action: string;
  check: string;
  prompt: string;
  everyDays: number;
  enabled: boolean;
  version: number;
  model: string | null;
  writes: string[];
  needs: string[];
  runs: number;
  modelRuns: number;
  waiting: number;
  skipped: number;
  failed: number;
  approvalRate: number | null;
  sitesOn: number;
  updatedAt: string;
}

export interface AdminRun extends AgentRun {
  siteId: string;
  userId: string;
  email: string;
  domain: string;
  agentName?: string | null;
  desk?: string | null;
  definitionVersion: number;
  tokensIn: number;
  tokensOut: number;
}

interface AdminSiteChoice {
  id: string;
  domain: string;
  ownerEmail: string;
}

const NAV = [
  { href: "/dashboard/admin", label: "Agents", exact: true },
  { href: "/dashboard/admin/runs", label: "Agent runs" },
  { href: "/dashboard/admin/users", label: "Users" },
  { href: "/dashboard/admin/sites", label: "Sites" },
  { href: "/dashboard/admin/spend", label: "Spend" },
];

export function AdminPage({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle: string;
  actions?: ReactNode;
  children: ReactNode;
}) {
  const pathname = usePathname();
  return (
    <Page wide title={title} subtitle={subtitle} actions={actions}>
      <nav aria-label="Admin" className="-mt-2 flex flex-wrap gap-2">
        {NAV.map((n) => {
          const on = n.exact ? pathname === n.href : pathname.startsWith(n.href);
          return (
            <Link
              key={n.href}
              href={n.href}
              className={cn(
                "inline-flex min-h-9 items-center rounded-full border px-3.5 text-[13px] font-semibold",
                on ? "border-ink bg-ink text-white" : "border-edge bg-panel text-sub hover:text-ink",
              )}
            >
              {n.label}
            </Link>
          );
        })}
      </nav>
      {children}
    </Page>
  );
}

export function Stat({
  label,
  value,
  hint,
  tone,
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: "bad";
}) {
  return (
    <div className="rounded-2xl border border-edge bg-panel p-3.5">
      <div className="text-xs text-faint">{label}</div>
      <div className={cn("font-display text-2xl font-bold", tone === "bad" ? "text-bad" : "text-ink")}>
        {value}
      </div>
      {hint && <div className="text-xs text-faint">{hint}</div>}
    </div>
  );
}

export function StatRow({ children }: { children: ReactNode }) {
  return <div className="grid gap-3 [grid-template-columns:repeat(auto-fit,minmax(170px,1fr))]">{children}</div>;
}

export function Pill({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={cn(
        "inline-flex min-h-9 cursor-pointer items-center rounded-[10px] border px-3.5 text-[13px] font-semibold",
        active ? "border-accent bg-accent text-white" : "border-edge2 bg-panel text-ink hover:bg-panel2",
      )}
    >
      {children}
    </button>
  );
}

export function Pager({
  pagination,
  onOffset,
}: {
  pagination: OffsetPagination | undefined;
  onOffset: (offset: number) => void;
}) {
  if (!pagination || pagination.total <= pagination.limit) return null;
  const { offset, limit, total, hasNext } = pagination;
  return (
    <div className="flex items-center justify-between gap-3 px-3 py-2 text-[13px] text-sub">
      <span>
        {offset + 1}–{Math.min(offset + limit, total)} of {total.toLocaleString("en-US")}
      </span>
      <div className="flex gap-2">
        <Pill active={false} onClick={() => onOffset(Math.max(0, offset - limit))}>
          Previous
        </Pill>
        {hasNext && (
          <Pill active={false} onClick={() => onOffset(offset + limit)}>
            Next
          </Pill>
        )}
      </div>
    </div>
  );
}

const RUN_STYLE: Record<AgentRunStatus, { label: string; cls: string; dot: string }> = {
  running: { label: "Running", cls: "bg-accent-soft text-accent-hi", dot: "#4f46e5" },
  queued: { label: "Queued", cls: "bg-panel2 text-[#334155]", dot: "#94a3b8" },
  waiting: { label: "Waiting", cls: "bg-warn/10 text-warn", dot: "#f59e0b" },
  done: { label: "Done", cls: "bg-good/10 text-good", dot: "#10b981" },
  skipped: { label: "Skipped", cls: "bg-bg text-faint", dot: "#cbd5e1" },
  failed: { label: "Failed", cls: "bg-bad/10 text-bad", dot: "#ef4444" },
  stopped: { label: "Stopped by you", cls: "bg-bg text-faint", dot: "#cbd5e1" },
};

export function RunChip({ status }: { status: AgentRunStatus }) {
  const s = RUN_STYLE[status];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 text-xs font-semibold leading-5", s.cls)}>
      <span
        className={cn("h-2 w-2 rounded-full", status === "running" && "animate-pulse")}
        style={{ background: s.dot }}
      />
      {s.label}
    </span>
  );
}

export function money(micros: number): string {
  const usd = micros / 1_000_000;
  return `$${usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function percent(rate: number | null | undefined): string {
  return rate === null || rate === undefined ? "—" : `${Math.round(rate * 100)}%`;
}

export function when(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function duration(start: string | null | undefined, end: string | null | undefined): string {
  if (!start || !end) return "—";
  const seconds = Math.max(0, (new Date(end).getTime() - new Date(start).getTime()) / 1000);
  if (seconds < 60) return `${seconds.toFixed(seconds < 10 ? 1 : 0)}s`;
  return `${Math.floor(seconds / 60)}m ${Math.round(seconds % 60)}s`;
}

export const TH = "px-3 py-2.5 text-left text-xs font-semibold text-faint whitespace-nowrap";
export const TD = "px-3 py-2.5 align-top text-sm";

export function useOffsetPage<T>(path: string | null) {
  const result = usePagedApi<T>(path);
  return { ...result, page: result.data as unknown as OffsetPage<T> | null };
}

const SITE_SEARCH_MS = 300;
const SITE_CHOICES = 20;

export function RunNowForm({
  agents,
  onQueued,
}: {
  agents: { key: string; name: string }[];
  onQueued?: (run: AdminRun) => void;
}) {
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [siteId, setSiteId] = useState("");
  const [agentKey, setAgentKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  useEffect(() => {
    const timer = setTimeout(() => setQuery(search.trim()), SITE_SEARCH_MS);
    return () => clearTimeout(timer);
  }, [search]);
  const params = new URLSearchParams({ limit: String(SITE_CHOICES) });
  if (query) params.set("q", query);
  const sites = useOffsetPage<AdminSiteChoice>(`/api/v1/admin/sites?${params}`);
  const choices = sites.page?.data ?? [];
  const chosenSite = choices.some((s) => s.id === siteId) ? siteId : (choices[0]?.id ?? "");
  const chosenAgent = agentKey || agents[0]?.key || "";

  const queue = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const run = await api<AdminRun>(`/api/v1/admin/sites/${encodeURIComponent(chosenSite)}/agent-runs`, {
        method: "POST",
        body: { agentKey: chosenAgent },
      });
      setMessage({ ok: true, text: `The run is queued on ${run.domain}, and it will show up in Agent runs.` });
      onQueued?.(run);
    } catch (e) {
      setMessage({ ok: false, text: e instanceof Error ? e.message : "Meelu could not queue the run." });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <span className="min-w-[180px] flex-1">
          <Input
            aria-label="Search sites"
            placeholder="Search sites by domain or owner email"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </span>
        <span className="min-w-[180px] flex-1">
          <Select
            aria-label="Site to run on"
            value={chosenSite}
            onChange={(e) => setSiteId(e.target.value)}
            disabled={choices.length === 0}
          >
            {choices.length === 0 && <option value="">No site matches this search</option>}
            {choices.map((s) => (
              <option key={s.id} value={s.id}>
                {s.domain} · {s.ownerEmail}
              </option>
            ))}
          </Select>
        </span>
        {agents.length > 1 && (
          <span className="min-w-[160px] flex-1">
            <Select aria-label="Agent to run" value={chosenAgent} onChange={(e) => setAgentKey(e.target.value)}>
              {agents.map((a) => (
                <option key={a.key} value={a.key}>
                  {a.name}
                </option>
              ))}
            </Select>
          </span>
        )}
        <Button variant="outline" disabled={busy || !chosenSite || !chosenAgent} onClick={() => void queue()}>
          {busy ? "Queueing…" : "Run now"}
        </Button>
      </div>
      {message && <p className={cn("text-sm", message.ok ? "text-good" : "text-bad")}>{message.text}</p>}
    </div>
  );
}
