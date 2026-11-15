"use client";

import { useEffect } from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { useAgentRuns, useSiteDesks, type SiteAgent } from "@/components/agents";
import { DESK_LABEL } from "@/components/desks";
import { DESK_ORDER, needList } from "@/features/desks/desk-info";
import { usePlan } from "@/features/plan/plan";
import { useApi, usePagedApi } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { cn } from "@/lib/utils";

const POLL_MS = 4000;

type RowState = "done" | "running" | "waiting" | "skipped";

interface Row {
  key: string;
  name: string;
  state: RowState;
  text: string;
  progress?: number;
}

interface CrawlJob {
  status: string;
  fetched: number;
  queued: number;
}

function crawlProgress(job: CrawlJob | undefined): { progress: number; text: string } {
  const total = job ? job.fetched + job.queued : 0;
  if (!job || total === 0) return { progress: 0, text: "Reading pages the way Google does…" };
  return {
    progress: Math.min(99, Math.round((job.fetched / total) * 100)),
    text: `Read ${job.fetched.toLocaleString()} of about ${total.toLocaleString()} pages, the way Google does…`,
  };
}

function RowIcon({ state }: { state: RowState }) {
  if (state === "done")
    return (
      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-good/15 text-good">
        <Check size={14} strokeWidth={3} />
      </span>
    );
  if (state === "running")
    return (
      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-soft">
        <span className="h-4 w-4 animate-spin rounded-full border-[2.5px] border-[#c7d2fe] border-t-accent" />
      </span>
    );
  if (state === "skipped")
    return (
      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-warn/10 font-bold text-warn">
        –
      </span>
    );
  return (
    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-panel2 font-bold text-faint">
      ·
    </span>
  );
}

const TEXT_COLOR: Record<RowState, string> = {
  done: "text-good",
  running: "text-accent-hi",
  waiting: "text-faint",
  skipped: "text-warn",
};

function deskRow(desk: string, agents: SiteAgent[], runningKeys: Set<string>): Row {
  const label = DESK_LABEL[desk as keyof typeof DESK_LABEL] ?? desk;
  const blocked = agents.filter((a) => a.missing.length > 0);
  if (blocked.length === agents.length) {
    const missing = [...new Set(agents.flatMap((a) => a.missing))];
    return {
      key: desk,
      name: label,
      state: "skipped",
      text: `Skipped until you connect ${needList(missing)}.`,
    };
  }
  const able = agents.filter((a) => a.missing.length === 0);
  const finished = able.filter((a) => a.lastRun && ["done", "waiting", "skipped", "failed"].includes(a.lastRun.status));
  const running = able.some((a) => runningKeys.has(a.key) || a.lastRun?.status === "running");
  if (finished.length === able.length) {
    const summary = finished.map((a) => a.lastRun?.summary).find((s) => s);
    return { key: desk, name: label, state: "done", text: summary ?? "It finished its first look." };
  }
  if (running || finished.length > 0) {
    return {
      key: desk,
      name: label,
      state: "running",
      text: `Working… ${finished.length} of ${able.length} checks done`,
    };
  }
  return { key: desk, name: label, state: "waiting", text: "Waiting to start" };
}

function auditRow(audit: SiteAgent | undefined): Row {
  const run = audit?.lastRun;
  if (run?.status === "done") {
    return { key: "audit", name: "Finding technical problems", state: "done", text: run.summary ?? "Done." };
  }
  if (run?.status === "running") {
    return { key: "audit", name: "Finding technical problems", state: "running", text: "Checking each page…" };
  }
  return { key: "audit", name: "Finding technical problems", state: "waiting", text: "Starts when Meelu has read your pages." };
}

export function FirstRunStep({ site }: { site: SiteProfile | null }) {
  const { free } = usePlan();
  const siteRefresh = useApi<SiteProfile>("/api/v1/site");
  const desks = useSiteDesks();
  const runs = useAgentRuns(50);
  const crawlJobs = usePagedApi<CrawlJob>("/api/v1/site/crawl-jobs?page_size=1");
  const current = siteRefresh.data ?? site;

  const refreshSite = siteRefresh.refresh;
  const refreshDesks = desks.refresh;
  const refreshRuns = runs.refresh;
  const refreshCrawl = crawlJobs.refresh;
  useEffect(() => {
    const timer = setInterval(() => {
      void refreshSite();
      void refreshDesks();
      void refreshRuns();
      void refreshCrawl();
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [refreshSite, refreshDesks, refreshRuns, refreshCrawl]);

  const runningKeys = new Set(
    (runs.data ?? []).filter((r) => r.status === "running" || r.status === "queued").map((r) => r.agentKey),
  );
  const domain = current?.domain ?? "your site";

  const crawlRow = (doneText: string): Row =>
    current?.lastCrawledAt
      ? { key: "crawl", name: "Reading your pages", state: "done", text: doneText }
      : { key: "crawl", name: "Reading your pages", state: "running", ...crawlProgress(crawlJobs.data?.data[0]) };
  const enabled = (desks.data ?? [])
    .filter((d) => d.enabled && d.agents.length > 0)
    .sort((a, b) => DESK_ORDER.indexOf(a.desk) - DESK_ORDER.indexOf(b.desk));
  const rows: Row[] = !free
    ? [
        current?.summary
          ? { key: "about", name: `Getting to know ${domain}`, state: "done", text: current.summary }
          : { key: "about", name: `Getting to know ${domain}`, state: "running", text: "Reading your homepage…" },
        crawlRow("Meelu read every page."),
        ...enabled.map((d) => deskRow(d.desk, d.agents, runningKeys)),
      ]
    : [crawlRow("Meelu read your pages."), auditRow(desks.audit)];

  const settled = rows.filter((r) => r.state === "done" || r.state === "skipped").length;
  const finished = desks.data !== null && settled === rows.length;
  const pct = Math.round((settled / rows.length) * 100);

  return (
    <main className="flex flex-1 justify-center px-4 pb-12 pt-6 sm:px-6">
      <div className="flex w-full max-w-[680px] flex-col gap-3.5">
        <h1 className="font-display text-[28px] font-bold leading-tight text-ink sm:text-[32px]">
          {!free
            ? finished
              ? "Your first look is ready"
              : `Meelu is looking at ${domain}`
            : finished
              ? "Your site check is ready"
              : `Meelu is checking ${domain}`}
        </h1>
        <p className="mb-1.5 text-base text-sub">
          {!free
            ? "Your agents are taking their first look, which can take a while. Once Meelu has read your pages you can continue to Home, and the rest will show up there."
            : "Meelu is checking your pages for technical problems, which takes a few minutes. The results will show up on Home."}
        </p>
        <div className="mb-2 h-1.5 overflow-hidden rounded-full bg-accent-soft">
          <i className="block h-full bg-accent transition-[width] duration-500" style={{ width: `${pct}%` }} />
        </div>
        {rows.map((r) => (
          <div key={r.key} className="flex items-start gap-3.5 rounded-[14px] border border-edge bg-panel px-4 py-3.5">
            <RowIcon state={r.state} />
            <div className="min-w-0 flex-1">
              <div className="font-semibold text-ink">{r.name}</div>
              <div className={cn("text-[13px]", TEXT_COLOR[r.state])}>{r.text}</div>
              {r.state === "running" && r.progress !== undefined && (
                <div
                  className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-accent-soft"
                  role="progressbar"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={r.progress}
                  aria-label="Pages read"
                >
                  <i
                    className={cn(
                      "block h-full bg-accent transition-[width] duration-500",
                      r.progress === 0 && "w-1/4 animate-pulse",
                    )}
                    style={r.progress > 0 ? { width: `${r.progress}%` } : undefined}
                  />
                </div>
              )}
            </div>
          </div>
        ))}
        {(finished || current?.lastCrawledAt) && (
          <div className="mt-2.5 flex justify-end">
            <Link
              href="/dashboard"
              className="inline-flex min-h-12 items-center rounded-xl bg-accent px-6 text-[15px] font-semibold text-white hover:bg-accent-hi"
            >
              {finished ? "See what Meelu found" : "Continue to Home"}
            </Link>
          </div>
        )}
      </div>
    </main>
  );
}
