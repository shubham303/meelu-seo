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

export function useAgentRuns(limit = 30, status?: AgentRunStatus | AgentRunStatus[]) {
  const params = new URLSearchParams({ limit: String(limit) });
  for (const s of status === undefined ? [] : [status].flat()) params.append("status", s);
  return useApi<AgentRun[]>(`/api/v1/site/agent-runs?${params}`);
}
