"use client";

import { api, usePagedApi } from "@/lib/use-api";
import { usePlan } from "@/features/plan/plan";

export type InsightKind = "win" | "drop" | "pattern" | "trend" | "check";
export type InsightArea = "traffic" | "search" | "signups" | "social" | "content" | "ai";
export type InsightState = "new" | "seen" | "useful" | "not_useful";

export interface Insight {
  id: string;
  agentKey: string;
  kind: InsightKind;
  area: InsightArea;
  title: string;
  body: string;
  how: string;
  confidence: "high" | "moderate";
  metric: string;
  period: string;
  event?: string | null;
  eventDate?: string | null;
  facts: { value: string; label: string }[];
  state: InsightState;
  suggestionRef?: string | null;
  createdAt: string;
}

export const INSIGHT_KIND_LABEL: Record<InsightKind, string> = {
  win: "Win",
  drop: "Drop",
  pattern: "Pattern",
  trend: "Trend",
  check: "Data check",
};

export const INSIGHT_KIND_STYLE: Record<InsightKind, string> = {
  win: "bg-[#ecfdf5] text-good",
  drop: "bg-[#fef2f2] text-bad",
  pattern: "bg-panel2 text-[#334155]",
  trend: "bg-accent-soft text-accent-hi",
  check: "bg-[#fffbeb] text-warn",
};

export const INSIGHT_KIND_COLOR: Record<InsightKind, string> = {
  win: "#059669",
  drop: "#dc2626",
  pattern: "#475569",
  trend: "#4f46e5",
  check: "#d97706",
};

export const INSIGHT_AREA_LABEL: Record<InsightArea, string> = {
  traffic: "Traffic",
  search: "Google search",
  signups: "Signups",
  social: "Social",
  content: "Content",
  ai: "AI assistants",
};

const INSIGHTS_PATH = "/api/v1/analytics/insights?page_size=100";

export function useInsights() {
  const { hasDesk } = usePlan();
  return usePagedApi<Insight>(hasDesk("analytics") ? INSIGHTS_PATH : null);
}

export function setInsightState(id: string, state: InsightState): Promise<Insight> {
  return api<Insight>(`/api/v1/analytics/insights/${id}`, { method: "PATCH", body: { state } });
}

export function discussInsightMessage(i: Insight): string {
  const lines = [
    `Let's discuss this insight: "${i.title}".`,
    "",
    i.body,
    `Measured: ${i.metric} · Period: ${i.period}`,
  ];
  if (i.event) lines.push(`Linked to: ${i.event}${i.eventDate ? ` (${i.eventDate})` : ""}`);
  if (i.facts.length > 0) lines.push(`Facts: ${i.facts.map((f) => `${f.value} ${f.label}`).join("; ")}`);
  lines.push(`How it was worked out: ${i.how}`, "", "Explain what it means for my site and what I could look at next.");
  return lines.join("\n");
}
