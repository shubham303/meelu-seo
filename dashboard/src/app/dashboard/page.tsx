"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { LineChart } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Spinner } from "@/components/ui";
import { AskMeeluButton } from "@/components/page";
import { isActiveRun, useAgentRuns, useSiteDesks } from "@/components/agents";
import { useSiteHealth } from "@/components/site-health";
import { useApi, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import type { SiteProfile } from "@/lib/types";
import type { PromptChip } from "@/features/prompt-chips/lib";
import { useAgentTasks } from "./agent-tasks";
import { AgentsStrip, FirstLook, WaitingForHistory, WorkingNow } from "./_home/agents";
import { BriefList, MoreLinks, useBrief } from "./_home/brief";
import { ConnectionsBlock } from "./_home/connections";
import { HealthCard, type CrawlStatus } from "./_home/health";
import { DAY_MS, FIRST_DAYS, greeting, plural, type Stage } from "./_home/lib";
import { usePreviousVisit } from "./_home/store";

const POLL_MS = 5000;
const LIVE_POLL_MS = 4000;
const IDLE_POLL_MS = 30000;

const STARTERS: PromptChip[] = [
  { label: "Why are these the top 3 today?", prompt: "Look at my open suggestions and insights. Why are these the most important today, and what can wait?" },
  { label: "What should I do this week?", prompt: "Look at my open suggestions and data. What should I do this week, and why?" },
  { label: "What happens before my first brief?", prompt: "What are my agents doing right now, and what will my first brief need?" },
];

const HEAD = ["You're done for today.", "One thing today.", "Two things today.", "Three things today."];

function longDate(ms: number): string {
  return new Date(ms).toLocaleDateString("en-US", { weekday: "long", month: "short", day: "numeric" });
}

export default function HomePage() {
  const { data: site, loading, error, refresh } = useApi<SiteProfile | null>("/api/v1/site");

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
            will bring their suggestions here.
          </p>
        </div>
      </PageEnter>
    );
  }
  return <Home key={site.id} site={site} refreshSite={refresh} />;
}

function Home({ site, refreshSite }: { site: SiteProfile; refreshSite: () => Promise<void> }) {
  const [now, setNow] = useState(() => Date.now());
  const desks = useSiteDesks();
  const runs = useAgentRuns(50);
  const waitingRuns = useAgentRuns(50, "waiting");
  const health = useSiteHealth();
  const crawlJobs = usePagedApi<unknown, { status: CrawlStatus }>("/api/v1/site/crawl-jobs?page_size=1");
  const previousVisit = usePreviousVisit(site.id);
  const { openRun } = useAgentTasks();

  const agents = useMemo(() => [...desks.agents.values()].filter((a) => a.deskEnabled), [desks.agents]);

  const ready = (runs.data !== null || runs.error !== null) && !(health.loading && health.score === null);
  const anyDone = (runs.data ?? []).some((r) => r.status === "done");
  const addedMs = new Date(site.createdAt).getTime();
  const stage: Stage | null = !ready
    ? null
    : !anyDone && !health.checked
      ? "just"
      : now - addedMs < FIRST_DAYS * DAY_MS
        ? "first"
        : "settled";

  const brief = useBrief({ agents: desks.agents, quickWinOnly: stage === "just" });

  const refreshSiteData = refreshSite;
  const refreshCrawl = crawlJobs.refresh;
  const refreshHealth = health.refresh;
  const refreshLatest = runs.refresh;
  const refreshWaiting = waitingRuns.refresh;
  const refreshRuns = useCallback(async () => {
    await Promise.all([refreshLatest(), refreshWaiting()]);
  }, [refreshLatest, refreshWaiting]);
  const refreshDesks = desks.refresh;
  const refreshBrief = brief.refresh;
  useEffect(() => {
    if (stage !== "just") return;
    const timer = setInterval(() => {
      setNow(Date.now());
      void refreshSiteData();
      void refreshCrawl();
      void refreshHealth();
      void refreshRuns();
      void refreshDesks();
      void refreshBrief();
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [stage, refreshSiteData, refreshCrawl, refreshHealth, refreshRuns, refreshDesks, refreshBrief]);

  const anyActive = (runs.data ?? []).some(isActiveRun);
  useEffect(() => {
    if (stage === null || stage === "just") return;
    const timer = setInterval(() => void refreshRuns(), anyActive ? LIVE_POLL_MS : IDLE_POLL_MS);
    return () => clearInterval(timer);
  }, [stage, anyActive, refreshRuns]);

  useEffect(() => {
    const onFocus = () => void refreshDesks();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshDesks]);

  const day = Math.floor((now - addedMs) / DAY_MS) + 1;
  const head =
    stage === "just"
      ? {
          label: `Added ${formatRelative(site.createdAt)} · ${site.domain}`,
          title: `Meelu is getting to know ${site.domain}`,
          sub: "Your agents are taking their first look, and each result will show up here when it is ready.",
        }
      : {
          label:
            stage === "first"
              ? `Day ${day} · added ${longDate(addedMs)} · ${site.domain}`
              : `${longDate(now)} · ${site.domain}`,
          title: `${greeting(now)}. ${
            brief.loading || !stage ? "" : brief.items.length === 0 ? "Nothing needs you today." : HEAD[brief.left]
          }`.trim(),
          sub:
            stage === "first"
              ? "Your agents have finished their first runs, and here is what they found so far."
              : brief.loading
                ? "Meelu is collecting what your agents found."
                : `You have ${plural(brief.openSuggestions, "open suggestion")} and ${plural(brief.newInsights, "new insight")}. Here are the ones that matter most today.`,
        };

  return (
    <PageEnter>
      <div className="flex flex-col gap-6">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0 flex-[1_1_420px]">
            <div className="mb-2 text-xs font-bold uppercase tracking-[.04em] text-faint">{head.label}</div>
            <h1 className="font-display text-[30px] font-bold leading-[1.15] text-ink sm:text-[34px]">{head.title}</h1>
            <p className="mt-2 text-base text-sub">{head.sub}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href="/dashboard/report"
              className="inline-flex min-h-10 items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2"
            >
              <LineChart size={16} aria-hidden />
              Progress report
            </Link>
            <AskMeeluButton askAction="ask-overview" askTitle="Ask Meelu — Home" askChips={STARTERS} />
          </div>
        </header>

        {desks.error && !desks.data && <p className="text-sm text-bad">{desks.error}</p>}
        {stage && desks.data && (
          <ConnectionsBlock siteId={site.id} stage={stage} agents={agents} onChanged={refreshDesks} />
        )}

        {!stage ? (
          <Spinner />
        ) : (
          <>
            <div className="flex flex-wrap items-start gap-6">
              <div className="flex min-w-0 flex-[1.7_1_440px] flex-col gap-[22px]">
                {stage === "just" ? (
                  <>
                    <FirstLook
                      site={site}
                      crawl={crawlJobs.data?.status ?? null}
                      health={health}
                      runs={runs.data}
                      agents={agents}
                    />
                    <WorkingNow runs={runs.data} agents={desks.agents} onOpen={openRun} />
                    {health.checked && brief.items.length > 0 && <BriefList brief={brief} quickWin />}
                  </>
                ) : (
                  <>
                    <BriefList brief={brief} />
                    {!brief.loading && <MoreLinks brief={brief} />}
                    {stage === "first" && <WaitingForHistory agents={agents} addedAt={site.createdAt} now={now} />}
                  </>
                )}
              </div>
              <HealthCard
                health={health}
                stage={stage}
                crawl={crawlJobs.data?.status ?? null}
                audit={desks.audit?.deskEnabled ? desks.audit : undefined}
                now={now}
              />
            </div>

            {stage !== "just" && (
              <AgentsStrip
                runs={runs.data}
                waiting={waitingRuns.data}
                loading={runs.loading}
                error={runs.error}
                agents={desks.agents}
                previousVisit={previousVisit}
                addedAt={site.createdAt}
                onOpen={openRun}
              />
            )}
          </>
        )}
      </div>
    </PageEnter>
  );
}
