"use client";

import { useMemo } from "react";
import { useApi } from "@/lib/use-api";
import type { DeskId } from "./desks";

export type AgentNeed = "search_console" | "analytics" | "business_profile" | "social" | "competitors";

export type AgentRunStatus = "queued" | "running" | "waiting" | "done" | "skipped" | "failed" | "stopped";

export interface AgentLastRun {
  status: AgentRunStatus;
  skipReason?: string | null;
  summary?: string | null;
  finishedAt?: string | null;
}

export interface SiteAgent {
  key: string;
  name: string;
  job: string;
  everyDays: number;
  needs: AgentNeed[];
  lastRun: AgentLastRun | null;
  missing: AgentNeed[];
}

export interface SiteDesk {
  desk: DeskId;
  enabled: boolean;
  agents: SiteAgent[];
}

export interface AgentRun {
  id: string;
  agentKey: string;
  definitionVersion?: number;
  status: AgentRunStatus;
  skipReason?: string | null;
  summary?: string | null;
  step?: string | null;
  error?: string | null;
  startedAt?: string | null;
  finishedAt?: string | null;
  createdAt: string;
}

export type AgentRunEventKind = "brief" | "text" | "tool" | "result" | "wrote" | "note";

export interface AgentRunEvent {
  seq: number;
  kind: AgentRunEventKind;
  data: Record<string, unknown>;
  createdAt: string;
}

export interface AgentRunEventsPage {
  run: AgentRun;
  events: AgentRunEvent[];
  hasMore: boolean;
}

export function isActiveRun(run: Pick<AgentRun, "status">): boolean {
  return run.status === "running" || run.status === "queued";
}

export function canStopRun(run: Pick<AgentRun, "status">): boolean {
  return run.status === "running" || run.status === "queued" || run.status === "waiting";
}

export function isWaitingRun(run: Pick<AgentRun, "status">): boolean {
  return run.status === "waiting";
}

export const NEED_LABEL: Record<AgentNeed, string> = {
  search_console: "Search Console",
  analytics: "Google Analytics",
  business_profile: "Google Business Profile",
  social: "X or LinkedIn",
  competitors: "your competitors",
};

const SITE_AUDIT = "site-audit";

export function useSiteDesks() {
  const desks = useApi<SiteDesk[]>("/api/v1/site/desks");
  const agents = useMemo(() => {
    const byKey = new Map<string, SiteAgent & { desk: DeskId; deskEnabled: boolean }>();
    for (const d of desks.data ?? []) {
      for (const a of d.agents) byKey.set(a.key, { ...a, desk: d.desk, deskEnabled: d.enabled });
    }
    return byKey;
  }, [desks.data]);
  const audit = useMemo(() => {
    const owner = (desks.data ?? []).find((d) => d.agents.some((a) => a.key === SITE_AUDIT));
    const hit = owner?.agents.find((a) => a.key === SITE_AUDIT);
    return owner && hit ? { ...hit, desk: owner.desk, deskEnabled: owner.enabled } : undefined;
  }, [desks.data]);
  return { ...desks, agents, audit };
}

const SKIP_SENTENCE: Record<string, string> = {
  nothing_new: "There was nothing new for this agent to look at, so it skipped the run.",
  competitors_full: "Your list of competitors is already full, so this agent skipped the run.",
  no_question_searches: "Search Console has no question searches for your site yet, so this agent skipped the run.",
  enough_suggested: "You already have suggested questions to review, so this agent skipped the run.",
};

interface Waiting {
  what: string;
  when: string;
}

const WAITING_FOR: Record<string, Waiting> = {
  needs_search_console: { what: "Search Console", when: "Search Console is connected and its first data arrives" },
  needs_analytics: {
    what: "Google Analytics",
    when: "Google Analytics is connected, a property is chosen and its first data arrives",
  },
  needs_business_profile: {
    what: "Google Business Profile",
    when: "you connect it and add a location to this site",
  },
  needs_social: { what: "X or LinkedIn", when: "you connect one of them" },
  needs_competitors: { what: "competitors", when: "you add one" },
  no_pages: { what: "the first crawl", when: "Meelu has read your pages" },
  no_page_types: { what: "page types", when: "Meelu has sorted your pages into types" },
  no_page_embeddings: { what: "your page text", when: "Meelu has finished reading the text of every page" },
  no_site_profile: { what: "a description of your website", when: "Meelu has written it" },
  no_tracked_questions: { what: "AI search questions", when: "you track one" },
  no_signup_event: {
    what: "key events in Google Analytics",
    when: "Google Analytics has enough of them for this site",
  },
  no_daily_data: {
    what: "data from Search Console or Google Analytics",
    when: "the first day of data arrives",
  },
  not_enough_history: { what: "more history", when: "there are 8 weeks of daily data" },
  no_competitor_backlinks: { what: "backlinks", when: "you fetch them on the Backlinks desk" },
  subscription: { what: "a plan that includes this agent", when: "you upgrade" },
  no_credits: { what: "credits", when: "you have credits again" },
};

export function waitingFor(reason: string | null | undefined): string | null {
  return (reason && WAITING_FOR[reason]?.what) || null;
}

export function waitingSentence(reason: string | null | undefined): string {
  const waiting = reason ? WAITING_FOR[reason] : undefined;
  if (waiting) return `Waiting for ${waiting.what}. It will start as soon as ${waiting.when}.`;
  return "Waiting for something it needs. It will start as soon as that is ready.";
}

export function skipSentence(reason: string | null | undefined): string {
  return (reason && SKIP_SENTENCE[reason]) || "This agent skipped the run.";
}

export function foundNothing(run: Pick<AgentRun, "status" | "skipReason">): boolean {
  return run.status === "skipped" && run.skipReason === "nothing_new";
}

export interface AgentRunSummary {
  total: number;
  done: number;
  waiting: number;
  skipped: number;
  failed: number;
  stopped: number;
  active: number;
}

export function useAgentRuns(limit = 30, status?: AgentRunStatus | AgentRunStatus[]) {
  const params = new URLSearchParams({ limit: String(limit) });
  for (const s of status === undefined ? [] : [status].flat()) params.append("status", s);
  return useApi<AgentRun[]>(`/api/v1/site/agent-runs?${params}`);
}
