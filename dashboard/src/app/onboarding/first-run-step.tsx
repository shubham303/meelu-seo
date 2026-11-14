"use client";

import { useEffect } from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { useAgentRuns, useSiteDesks, type SiteAgent } from "@/components/agents";
import { DESK_LABEL } from "@/components/desks";
import { DESK_ORDER, needList } from "@/features/desks/desk-info";
import { useApi } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { cn } from "@/lib/utils";

const POLL_MS = 4000;

type RowState = "done" | "running" | "waiting" | "skipped";

interface Row {
  key: string;
  name: string;
  state: RowState;
  text: string;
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
      text: `Skipped — connect ${needList(missing)} any time to turn this on.`,
    };
  }
  const able = agents.filter((a) => a.missing.length === 0);
  const finished = able.filter((a) => a.lastRun && ["done", "skipped", "failed"].includes(a.lastRun.status));
  const running = able.some((a) => runningKeys.has(a.key) || a.lastRun?.status === "running");
  if (finished.length === able.length) {
    const summary = finished.map((a) => a.lastRun?.summary).find((s) => s);
    return { key: desk, name: label, state: "done", text: summary ?? "Finished its first look." };
  }
  if (running || finished.length > 0) {
    return {
      key: desk,
      name: label,
      state: "running",
      text: `Working… ${finished.length} of ${able.length} checks finished`,
    };
  }
  return { key: desk, name: label, state: "waiting", text: "Waiting to start" };
}

export function FirstRunStep({ site }: { site: SiteProfile | null }) {
  const siteRefresh = useApi<SiteProfile>("/api/v1/site");
  const desks = useSiteDesks();
  const runs = useAgentRuns(50);
  const current = siteRefresh.data ?? site;

  const refreshSite = siteRefresh.refresh;
  const refreshDesks = desks.refresh;
  const refreshRuns = runs.refresh;
  useEffect(() => {
    const timer = setInterval(() => {
      void refreshSite();
      void refreshDesks();
      void refreshRuns();
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [refreshSite, refreshDesks, refreshRuns]);

  const runningKeys = new Set(
    (runs.data ?? []).filter((r) => r.status === "running" || r.status === "queued").map((r) => r.agentKey),
  );
  const domain = current?.domain ?? "your site";

  const rows: Row[] = [
    current?.summary
      ? { key: "about", name: `Getting to know ${domain}`, state: "done", text: current.summary }
      : { key: "about", name: `Getting to know ${domain}`, state: "running", text: "Reading your homepage…" },
    current?.lastCrawledAt
      ? { key: "crawl", name: "Reading your pages", state: "done", text: "Every page was read." }
      : { key: "crawl", name: "Reading your pages", state: "running", text: "Reading pages the way Google does…" },
  ];
  const enabled = (desks.data ?? [])
    .filter((d) => d.enabled && d.agents.length > 0)
    .sort((a, b) => DESK_ORDER.indexOf(a.desk) - DESK_ORDER.indexOf(b.desk));
  for (const d of enabled) rows.push(deskRow(d.desk, d.agents, runningKeys));

  const settled = rows.filter((r) => r.state === "done" || r.state === "skipped").length;
  const finished = desks.data !== null && settled === rows.length;
  const pct = Math.round((settled / rows.length) * 100);

  return (
    <main className="flex flex-1 justify-center px-4 pb-12 pt-6 sm:px-6">
      <div className="flex w-full max-w-[680px] flex-col gap-3.5">
        <h1 className="font-display text-[28px] font-bold leading-tight text-ink sm:text-[32px]">
          {finished ? "Your first look is ready" : `Meelu is looking at ${domain}`}
        </h1>
        <p className="mb-1.5 text-base text-sub">
          Your agents are taking their first look. This can take a while — you can go to Home now and
          results will appear as they finish.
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
            </div>
          </div>
        ))}
        <div className="mt-2.5 flex justify-end">
          <Link
            href="/dashboard"
            className={cn(
              "inline-flex min-h-12 items-center rounded-xl px-6 text-[15px] font-semibold",
              finished ? "bg-accent text-white hover:bg-accent-hi" : "bg-edge text-sub hover:bg-edge2",
            )}
          >
            {finished ? "See what Meelu found" : "Go to Home now"}
          </Link>
        </div>
      </div>
    </main>
  );
}
