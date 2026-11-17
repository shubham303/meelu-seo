"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Spinner } from "@/components/ui";
import { useAgentRuns, useSiteDesks } from "@/components/agents";
import { usePlan } from "@/features/plan/plan";
import { usePagedApi, useApi } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { useAgentTasks } from "./agent-tasks";
import { AskBox } from "./_home/ask";
import { DeskGrid, WorkingNow, type CrawlStatus } from "./_home/agents";
import { ConnectionsBlock } from "./_home/connections";
import { DAY_MS } from "./_home/lib";

const LIVE_POLL_MS = 4000;
const IDLE_POLL_MS = 30000;
const FIRST_VISIT_MS = DAY_MS;

export default function HomePage() {
  const { data: site, loading, error } = useApi<SiteProfile | null>("/api/v1/site");

  if (loading && !site) {
    return (
      <PageEnter>
        <Spinner />
      </PageEnter>
    );
  }
  if (error && !site) {
    return (
      <PageEnter>
        <p className="py-16 text-center text-bad">{error}</p>
      </PageEnter>
    );
  }
  if (!site) {
    return (
      <PageEnter>
        <div className="mx-auto max-w-xl py-16 text-center">
          <h1 className="font-display text-3xl font-bold text-ink">Good to see you</h1>
          <p className="mt-3 text-sm text-sub">
            Add a website from the picker at the top of the sidebar. Meelu reads it right away, and your agents
            start working on it here.
          </p>
        </div>
      </PageEnter>
    );
  }
  return <Home key={site.id} site={site} />;
}

function Home({ site }: { site: SiteProfile }) {
  const [now, setNow] = useState(() => Date.now());
  const desks = useSiteDesks();
  const runs = useAgentRuns(50, ["running", "queued"]);
  const crawlJobs = usePagedApi<unknown, { status: CrawlStatus }>("/api/v1/site/crawl-jobs?page_size=1");
  const { openRun } = useAgentTasks();
  const { hasDesk } = usePlan();

  const firstVisit = now - new Date(site.createdAt).getTime() < FIRST_VISIT_MS;
  const crawl = crawlJobs.data?.status ?? null;
  const activeRuns = useMemo(() => runs.data ?? [], [runs.data]);
  const activeByAgent = useMemo(() => new Map(activeRuns.map((r) => [r.agentKey, r])), [activeRuns]);
  const enabledAgents = useMemo(() => [...desks.agents.values()].filter((a) => a.deskEnabled), [desks.agents]);
  const running = activeRuns.filter((r) => r.status === "running").length;
  const busy = activeRuns.length > 0 || !!crawl?.active;

  const refreshRuns = runs.refresh;
  const refreshCrawl = crawlJobs.refresh;
  const refreshDesks = desks.refresh;
  const refreshAll = useCallback(async () => {
    setNow(Date.now());
    await Promise.all([refreshRuns(), refreshCrawl()]);
  }, [refreshRuns, refreshCrawl]);

  useEffect(() => {
    const timer = setInterval(() => void refreshAll(), busy ? LIVE_POLL_MS : IDLE_POLL_MS);
    return () => clearInterval(timer);
  }, [busy, refreshAll]);

  const lastActive = useRef(activeRuns.length);
  useEffect(() => {
    if (activeRuns.length < lastActive.current) void refreshDesks();
    lastActive.current = activeRuns.length;
  }, [activeRuns.length, refreshDesks]);

  useEffect(() => {
    const onFocus = () => {
      void refreshDesks();
      void refreshAll();
    };
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshDesks, refreshAll]);

  const onStopped = useCallback(() => {
    void refreshRuns();
    void refreshDesks();
  }, [refreshRuns, refreshDesks]);

  return (
    <PageEnter>
      <div className="flex max-w-[1040px] flex-col gap-7">
        {firstVisit && (
          <p className="inline-flex items-center gap-2 self-start rounded-full bg-good/10 px-3 py-1.5 text-[13px] font-semibold text-good">
            <Check size={14} strokeWidth={2.6} aria-hidden />
            {site.domain} is added. Your agents have started.
          </p>
        )}
        <AskBox
          title={firstVisit ? "What would you like to know about your website?" : "What should we work on today?"}
        />

        {desks.data && (
          <ConnectionsBlock siteId={site.id} first={firstVisit} agents={enabledAgents} onChanged={refreshDesks} />
        )}

        <section aria-labelledby="agents-title" className="flex flex-col gap-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2.5">
            <h2 id="agents-title" className="font-display text-[22px] font-bold text-ink">
              Your agents
            </h2>
            <div className="flex flex-wrap items-center gap-2 text-[13px]">
              {running > 0 && (
                <span className="rounded-full bg-accent-soft px-2.5 py-1 font-semibold text-accent-hi">
                  {running} running
                </span>
              )}
              <Link href="/dashboard/report" className="ml-1.5 font-semibold text-accent-hi hover:underline">
                Progress report
              </Link>
              <Link href="/dashboard/agents" className="ml-1.5 font-semibold text-accent-hi hover:underline">
                Agent activity →
              </Link>
            </div>
          </div>

          {runs.error && !runs.data && <p className="text-sm text-bad">{runs.error}</p>}
          <WorkingNow runs={activeRuns} agents={desks.agents} crawl={crawl} onOpen={openRun} onStopped={onStopped} />

          {desks.error && !desks.data ? (
            <p className="text-sm text-bad">{desks.error}</p>
          ) : !desks.data ? (
            <Spinner />
          ) : (
            <DeskGrid desks={desks.data} active={activeByAgent} hasDesk={hasDesk} now={now} />
          )}
        </section>
      </div>
    </PageEnter>
  );
}
