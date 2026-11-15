"use client";

import { useMemo } from "react";
import { useApi } from "@/lib/use-api";
import type { DeskId } from "./desks";

export type AgentNeed = "search_console" | "analytics" | "business_profile" | "social" | "competitors";

export type AgentRunStatus = "queued" | "running" | "done" | "skipped" | "failed";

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
  subscription: "This agent is not part of your plan, so it did not run.",
  no_credits: "You had no credits left, so this run was skipped.",
  not_enough_history: "This agent needs a few more weeks of daily data, so it skipped the run.",
  no_page_types: "Meelu has not sorted your pages into types yet, so this agent skipped the run.",
  no_signup_event: "Google Analytics does not have enough key events for this site yet, so this agent skipped the run.",
  no_competitor_backlinks: "Meelu has no backlinks for your site yet, so this agent had nothing to compare and skipped the run.",
  no_tracked_questions: "You do not track any AI search questions yet, so this agent skipped the run.",
  no_site_profile: "Meelu has not read your website yet, so this agent skipped the run.",
  competitors_full: "Your list of competitors is already full, so this agent skipped the run.",
  no_question_searches: "Search Console has no question searches for your site yet, so this agent skipped the run.",
};

export function skipSentence(reason: string | null | undefined): string {
  if (reason?.startsWith("needs_")) {
    const need = reason.slice("needs_".length) as AgentNeed;
    if (need in NEED_LABEL) return `This agent skipped the run because it needs ${NEED_LABEL[need]} to be connected first.`;
  }
  return (reason && SKIP_SENTENCE[reason]) || "This agent skipped the run.";
}

export function foundNothing(run: Pick<AgentRun, "status" | "skipReason">): boolean {
  return run.status === "skipped" && run.skipReason === "nothing_new";
}

export interface AgentRunSummary {
  total: number;
  done: number;
  skipped: number;
  failed: number;
  active: number;
}

export function useAgentRuns(limit = 30, status?: AgentRunStatus | AgentRunStatus[]) {
  const params = new URLSearchParams({ limit: String(limit) });
  for (const s of status === undefined ? [] : [status].flat()) params.append("status", s);
  return useApi<AgentRun[]>(`/api/v1/site/agent-runs?${params}`);
}
