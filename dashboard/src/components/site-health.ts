"use client";

import { useCallback, useMemo } from "react";
import { useApi } from "@/lib/use-api";
import type { SiteIssueSeverity } from "@/lib/types";

interface IssueHead {
  kind: string;
  title: string;
  issue: string;
  severity: SiteIssueSeverity;
}

interface PageIssueGroup extends IssueHead {
  pages: number;
}

export interface AuditSummary {
  run: { id: string; createdAt: string; finishedAt?: string | null };
  site: { open: number; rejected: number };
  pages: { open: number; rejected: number };
  openSiteIssues: IssueHead[];
  openPageIssues: PageIssueGroup[];
}

interface PageStats {
  pages: number;
  gone: number;
  lastCrawledAt: string | null;
}

const WEIGHT: Record<SiteIssueSeverity, number> = { p0: 30, p1: 15, p2: 6, p3: 2 };

export function healthScore(summary: AuditSummary, livePages: number): number {
  let penalty = 0;
  for (const issue of summary.openSiteIssues) penalty += WEIGHT[issue.severity] ?? 0;
  for (const group of summary.openPageIssues) {
    const share = livePages > 0 ? Math.min(1, group.pages / livePages) : 1;
    penalty += (WEIGHT[group.severity] ?? 0) * Math.max(share, 0.15);
  }
  return Math.max(0, Math.min(100, Math.round(100 - penalty)));
}

export function useSiteHealth() {
  const summary = useApi<AuditSummary>("/api/v1/site/technical-seo/summary");
  const stats = useApi<PageStats>("/api/v1/site/pages/stats");
  const refreshSummary = summary.refresh;
  const refreshStats = stats.refresh;
  const refresh = useCallback(
    () => Promise.all([refreshSummary(), refreshStats()]).then(() => undefined),
    [refreshSummary, refreshStats],
  );
  return useMemo(() => {
    const live = stats.data ? stats.data.pages - stats.data.gone : 0;
    const s = summary.data;
    const problems = s ? s.openSiteIssues.length + s.openPageIssues.length : 0;
    const serious = s
      ? [...s.openSiteIssues, ...s.openPageIssues].filter((i) => i.severity === "p0" || i.severity === "p1").length
      : 0;
    return {
      loading: summary.loading || stats.loading,
      checked: s !== null,
      score: s ? healthScore(s, live) : null,
      problems,
      serious,
      livePages: live,
      lastCrawledAt: stats.data?.lastCrawledAt ?? null,
      checkedAt: s ? (s.run.finishedAt ?? s.run.createdAt) : null,
      runId: s?.run.id ?? null,
      error: summary.error && !/not been audited/.test(summary.error) ? summary.error : null,
      refresh,
    };
  }, [summary.data, summary.loading, summary.error, stats.data, stats.loading, refresh]);
}
