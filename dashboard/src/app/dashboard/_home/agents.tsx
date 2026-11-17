"use client";

import Link from "next/link";
import { ChevronRight, Lock } from "lucide-react";
import { stepLine } from "@/components/agent/tool-labels";
import {
  NEED_LABEL,
  foundNothing,
  waitingFor,
  type AgentRun,
  type SiteAgent,
  type SiteDesk,
} from "@/components/agents";
import { DESK_COLOR, DESK_LABEL } from "@/components/desks";
import { StopRunButton } from "@/features/agent-runs/stop-run";
import { showPaywall } from "@/features/plan/paywall-signal";
import { cn } from "@/lib/utils";
import { DAY_MS, daysAgo, firstSentence, inDays, type HomeAgent } from "./lib";

const SITE_AUDIT = "site-audit";

export interface CrawlStatus {
  state: string;
  active: boolean;
  fetched: number;
  queued: number;
  discovered: number;
  pages: number;
  lastCrawledAt?: string | null;
}

type Tone = "running" | "next" | "waiting" | "done" | "quiet" | "off";

const DOT: Record<Tone, string> = {
  running: "bg-accent",
  next: "bg-[#94a3b8]",
  waiting: "bg-[#d97706]",
  done: "bg-good",
  quiet: "bg-edge2",
  off: "bg-edge2",
};

const LINE: Record<Tone, string> = {
  running: "text-accent-hi",
  next: "text-sub",
  waiting: "text-[#92400e]",
  done: "text-sub",
  quiet: "text-faint",
  off: "text-faint",
};

function crawlProgress(crawl: CrawlStatus | null): { pct: number; text: string } | null {
  if (!crawl?.active) return null;
  const total = Math.max(crawl.discovered, crawl.fetched + crawl.queued, crawl.fetched, 1);
  return {
    pct: Math.min(99, Math.round((crawl.fetched / total) * 100)),
    text: `${crawl.fetched.toLocaleString("en-US")} of about ${total.toLocaleString("en-US")} pages read`,
  };
}

function shortResult(summary: string | null | undefined): string {
  const s = firstSentence(summary).replace(/\.$/, "");
  return s.length > 90 ? `${s.slice(0, 87).trimEnd()}…` : s;
}

function agentLine(agent: SiteAgent, active: AgentRun | undefined, now: number): { tone: Tone; text: string } {
  if (active?.status === "running") return { tone: "running", text: `Running now · ${stepLine(active.step)}` };
  if (active?.status === "queued") return { tone: "next", text: "Up next" };
  if (agent.missing.length > 0) return { tone: "waiting", text: `Waiting for ${NEED_LABEL[agent.missing[0]]}` };
  const last = agent.lastRun;
  if (!last) return { tone: "quiet", text: "Not run yet. It starts on its own." };
  if (last.status === "waiting") return { tone: "waiting", text: `Waiting for ${waitingFor(last.skipReason) ?? "something it needs"}` };
  if (last.status === "running") return { tone: "running", text: "Running now" };
  if (last.status === "queued") return { tone: "next", text: "Up next" };
  const at = last.finishedAt ?? null;
  const next = at ? new Date(at).getTime() + agent.everyDays * DAY_MS : null;
  if (last.status === "failed") return { tone: "quiet", text: at ? `Did not finish ${daysAgo(at, now)}. It will try again.` : "Did not finish. It will try again." };
  if (last.status === "stopped") return { tone: "quiet", text: at ? `Stopped by you ${daysAgo(at, now)}` : "Stopped by you" };
  if (last.status === "done") {
    const result = shortResult(last.summary);
    return { tone: "done", text: `Ran ${at ? daysAgo(at, now) : "recently"}${result ? ` · ${result}` : ""}` };
  }
  if (foundNothing({ status: last.status, skipReason: last.skipReason }) && next && next > now)
    return { tone: "quiet", text: `Nothing new last time · next run ${inDays(next, now)}` };
  return { tone: "quiet", text: next && next > now ? `Next run ${inDays(next, now)}` : "Runs again soon" };
}

export function WorkingNow({
  runs,
  agents,
  crawl,
  onOpen,
  onStopped,
}: {
  runs: AgentRun[];
  agents: Map<string, HomeAgent>;
  crawl: CrawlStatus | null;
  onOpen: (runId: string) => void;
  onStopped: () => void;
}) {
  const sorted = [...runs].sort((a, b) => (a.status === b.status ? 0 : a.status === "running" ? -1 : 1));
  const progress = crawlProgress(crawl);
  const auditActive = sorted.some((r) => r.agentKey === SITE_AUDIT);
  if (sorted.length === 0 && !progress) return null;

  return (
    <div className="flex flex-col overflow-hidden rounded-2xl border border-[#c7d2fe] bg-panel">
      <div className="bg-accent-soft px-4 py-2.5 text-xs font-bold uppercase tracking-[.04em] text-accent-hi">
        Working now
      </div>
      {progress && !auditActive && (
        <div className="flex flex-wrap items-center gap-3.5 border-t border-accent-soft px-4 py-3.5">
          <Pulse live />
          <span className="min-w-0 flex-[1_1_240px]">
            <span className="block text-[15px] font-bold text-ink">
              Site audit <span className="text-xs font-medium text-faint">{DESK_LABEL["technical-seo"]}</span>
            </span>
            <span className="block text-[13px] text-accent-hi">Reading your pages before it checks each one for problems</span>
          </span>
          <Progress progress={progress} />
        </div>
      )}
      {sorted.map((r) => {
        const agent = agents.get(r.agentKey);
        const live = r.status === "running";
        const crawlBar = r.agentKey === SITE_AUDIT ? progress : null;
        return (
          <div
            key={r.id}
            role="button"
            tabIndex={0}
            onClick={() => onOpen(r.id)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onOpen(r.id);
              }
            }}
            className="flex cursor-pointer flex-wrap items-center gap-3.5 border-t border-accent-soft px-4 py-3.5 hover:bg-panel2/60"
          >
            <Pulse live={live} />
            <span className="min-w-0 flex-[1_1_240px]">
              <span className="block text-[15px] font-bold text-ink">
                {agent?.name ?? r.agentKey.replace(/[-_]+/g, " ")}{" "}
                {agent && <span className="text-xs font-medium text-faint">{DESK_LABEL[agent.desk]}</span>}
              </span>
              <span className={cn("block text-[13px]", live ? "text-accent-hi" : "text-sub")}>
                {live ? `${stepLine(r.step)}…` : "Up next. It starts when a slot frees up."}
              </span>
            </span>
            {crawlBar && <Progress progress={crawlBar} />}
            <span className="text-xs text-faint">{live ? "Running" : "Queued"}</span>
            <StopRunButton path={`/api/v1/site/agent-runs/${encodeURIComponent(r.id)}/stop`} onStopped={onStopped} />
            <span className="inline-flex items-center gap-1 text-[13px] font-semibold text-accent-hi">
              Watch <ChevronRight size={14} aria-hidden />
            </span>
          </div>
        );
      })}
    </div>
  );
}

function Pulse({ live }: { live: boolean }) {
  return (
    <span className="relative inline-flex h-2.5 w-2.5 shrink-0" aria-hidden>
      {live && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-60" />}
      <span className={cn("relative inline-flex h-2.5 w-2.5 rounded-full", live ? "bg-accent" : "bg-[#94a3b8]")} />
    </span>
  );
}

function Progress({ progress }: { progress: { pct: number; text: string } }) {
  return (
    <span className="flex flex-[0_1_200px] flex-col gap-1">
      <span className="h-1.5 overflow-hidden rounded-full bg-[#e0e7ff]">
        <span className="block h-full rounded-full bg-accent transition-[width] duration-500" style={{ width: `${progress.pct}%` }} />
      </span>
      <span className="text-[11px] text-sub">{progress.text}</span>
    </span>
  );
}

export function DeskGrid({
  desks,
  active,
  hasDesk,
  now,
}: {
  desks: SiteDesk[];
  active: Map<string, AgentRun>;
  hasDesk: (desk: string) => boolean;
  now: number;
}) {
  return (
    <div className="grid gap-3.5 [grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))]">
      {desks.map((d) => {
        const locked = !hasDesk(d.desk);
        return (
          <section
            key={d.desk}
            aria-label={DESK_LABEL[d.desk]}
            className="flex flex-col overflow-hidden rounded-2xl border border-edge bg-panel"
          >
            <div className="flex items-center justify-between gap-2 border-b border-panel2 px-4 py-3">
              <span className="flex items-center gap-2 text-[15px] font-bold text-ink">
                <span className="h-[9px] w-[9px] rounded-[3px]" style={{ background: DESK_COLOR[d.desk] }} aria-hidden />
                {DESK_LABEL[d.desk]}
              </span>
              {locked ? (
                <button
                  type="button"
                  onClick={showPaywall}
                  className="inline-flex cursor-pointer items-center gap-1 text-xs font-semibold text-accent-hi hover:underline"
                >
                  <Lock size={12} aria-hidden /> Upgrade
                </button>
              ) : !d.enabled ? (
                <Link href="/dashboard/settings?tab=desks" className="text-xs font-semibold text-faint hover:text-ink">
                  Turned off
                </Link>
              ) : null}
            </div>
            {d.agents.map((a) => {
              const line = locked
                ? { tone: "off" as Tone, text: "Included in a paid plan" }
                : !d.enabled
                  ? { tone: "off" as Tone, text: "This desk is turned off" }
                  : agentLine(a, active.get(a.key), now);
              const row = (
                <>
                  <span className={cn("h-2.5 w-2.5 shrink-0 rounded-full", DOT[line.tone])} aria-hidden />
                  <span className="min-w-0 flex-1 text-left">
                    <span className="block truncate text-sm font-semibold text-ink">{a.name}</span>
                    <span className={cn("block truncate text-xs", LINE[line.tone])} title={line.text}>
                      {line.text}
                    </span>
                  </span>
                </>
              );
              return locked ? (
                <button
                  key={a.key}
                  type="button"
                  onClick={showPaywall}
                  className="flex cursor-pointer items-center gap-2.5 border-b border-bg px-4 py-2.5 hover:bg-panel2/60"
                >
                  {row}
                </button>
              ) : (
                <div key={a.key} className="flex items-center gap-2.5 border-b border-bg px-4 py-2.5" title={a.job}>
                  {row}
                </div>
              );
            })}
          </section>
        );
      })}
    </div>
  );
}
