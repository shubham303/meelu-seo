"use client";

import { useMemo } from "react";
import Link from "next/link";
import { HealthRing } from "@/components/health-ring";
import type { useSiteHealth } from "@/components/site-health";
import { Spinner } from "@/components/ui";
import { useApi, usePagedApi } from "@/lib/use-api";
import type { SiteIssueGroup } from "@/lib/types";
import { DAY_MS, dayLabel, futureDay, plural, type HomeAgent, type Stage } from "./lib";

type Health = ReturnType<typeof useSiteHealth>;

interface AuditRun {
  id: string;
  createdAt: string;
  finishedAt?: string | null;
}

export interface CrawlStatus {
  state: string;
  active: boolean;
  fetched: number;
  queued: number;
  discovered: number;
  pages: number;
  lastCrawledAt?: string | null;
  lastCrawlComplete: boolean;
}

const GROUPS = "/api/v1/site/technical-seo/groups";
const SERIOUS = new Set(["p0", "p1"]);

function groupKey(g: SiteIssueGroup): string {
  return `${g.scope}:${g.kind}`;
}

function useHealthChanges(runId: string | null) {
  const runs = usePagedApi<AuditRun>(runId ? "/api/v1/site/technical-seo/runs?page_size=2" : null);
  const latest = runs.data?.data[0] ?? null;
  const previous = latest?.id === runId ? (runs.data?.data[1] ?? null) : null;
  const q = (id: string | undefined, state: string) => (id ? `${GROUPS}?runId=${id}&state=${state}` : null);
  const nowOpen = useApi<SiteIssueGroup[]>(q(previous ? latest?.id : undefined, "open"));
  const nowRejected = useApi<SiteIssueGroup[]>(q(previous ? latest?.id : undefined, "rejected"));
  const thenOpen = useApi<SiteIssueGroup[]>(q(previous?.id, "open"));
  const thenRejected = useApi<SiteIssueGroup[]>(q(previous?.id, "rejected"));

  const openNow = nowOpen.data;
  const rejectedNow = nowRejected.data;
  const openThen = thenOpen.data;
  const rejectedThen = thenRejected.data;
  const failed = !!(nowOpen.error || nowRejected.error || thenOpen.error || thenRejected.error);

  return useMemo(() => {
    if (!runs.data) return { loading: runs.loading, previous: null, added: [], fixed: [] };
    if (!previous) return { loading: false, previous: null, added: [], fixed: [] };
    if (!openNow || !rejectedNow || !openThen || !rejectedThen) {
      return { loading: !failed, previous: null, added: [], fixed: [] };
    }
    const now = new Set([...openNow, ...rejectedNow].map(groupKey));
    const then = new Set([...openThen, ...rejectedThen].map(groupKey));
    return {
      loading: false,
      previous,
      added: openNow.filter((g) => !then.has(groupKey(g))),
      fixed: openThen.filter((g) => !now.has(groupKey(g))),
    };
  }, [runs.data, runs.loading, previous, openNow, rejectedNow, openThen, rejectedThen, failed]);
}

export function HealthCard({
  health,
  stage,
  crawl,
  audit,
  now,
}: {
  health: Health;
  stage: Stage;
  crawl: CrawlStatus | null;
  audit: HomeAgent | undefined;
  now: number;
}) {
  const changes = useHealthChanges(stage === "settled" ? health.runId : null);
  const next =
    audit?.lastRun?.finishedAt && audit.everyDays
      ? `Next check: ${futureDay(new Date(audit.lastRun.finishedAt).getTime() + audit.everyDays * DAY_MS, now)}`
      : audit
        ? "The first check runs soon"
        : "Site audit is off";

  return (
    <section
      aria-label="Site health"
      className="flex min-w-0 flex-[1_1_300px] flex-col gap-4 rounded-[18px] border border-edge bg-panel p-[22px]"
    >
      {health.loading && health.score === null ? (
        <Spinner className="py-10" />
      ) : health.score === null ? (
        <div className="flex flex-wrap items-center gap-[18px]">
          <div className="relative h-[112px] w-[112px] shrink-0">
            <svg width="112" height="112" viewBox="0 0 120 120" aria-hidden>
              <circle cx="60" cy="60" r="52" fill="none" stroke="var(--color-accent-soft)" strokeWidth="12" />
              <circle
                className="animate-pulse"
                cx="60"
                cy="60"
                r="52"
                fill="none"
                stroke="#c7d2fe"
                strokeWidth="12"
                strokeDasharray="40 287"
                transform="rotate(-90 60 60)"
              />
            </svg>
            <div className="absolute inset-0 flex items-center justify-center text-[13px] font-semibold text-accent-hi">
              Checking…
            </div>
          </div>
          <div className="flex-[1_1_120px]">
            <h2 className="font-display text-lg font-bold text-ink">Site health</h2>
            {health.error ? (
              <div className="text-[13px] text-bad">{health.error}</div>
            ) : (
              <>
                <div className="text-[13px] text-sub">
                  {crawl?.active
                    ? `${crawl.fetched.toLocaleString("en-US")} of ${Math.max(crawl.discovered, crawl.fetched).toLocaleString("en-US")} pages checked so far.`
                    : crawl && crawl.pages > 0
                      ? `Meelu read ${plural(crawl.pages, "page")} and is scoring them next.`
                      : "Meelu has not checked your pages yet."}
                </div>
                <div className="text-[13px] text-faint">You will see the score once Meelu has checked your pages.</div>
              </>
            )}
          </div>
        </div>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-[18px]">
            <HealthRing score={health.score} size={112} />
            <div className="flex-[1_1_120px]">
              <h2 className="font-display text-lg font-bold text-ink">Site health</h2>
              {stage !== "settled" && <div className="text-[13px] font-semibold text-accent-hi">Your first score</div>}
              {health.checkedAt && (
                <div className="text-[13px] text-faint">
                  Checked {plural(health.livePages, "page")} {dayLabel(health.checkedAt, now)}
                </div>
              )}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Num value={health.problems} label={health.problems === 1 ? "open problem" : "open problems"} />
            <Num value={health.serious} label="serious" tone="bad" />
            {changes.previous && changes.fixed.length > 0 && (
              <Num value={changes.fixed.length} label="fixed since last check" tone="good" />
            )}
          </div>
          {stage === "settled" && <Changes changes={changes} now={now} />}
        </>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2.5 border-t border-edge pt-3">
        <span className="text-[13px] text-faint">{next}</span>
        <Link
          href="/dashboard/site-health"
          className="inline-flex min-h-[38px] items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2"
        >
          Open Site health
        </Link>
      </div>
    </section>
  );
}

function Num({ value, label, tone }: { value: number; label: string; tone?: "bad" | "good" }) {
  const box =
    tone === "bad"
      ? "border-[#fecaca] bg-[#fef2f2]"
      : tone === "good"
        ? "border-[#a7f3d0] bg-[#ecfdf5]"
        : "border-edge bg-bg";
  const ink = tone === "bad" ? "text-bad" : tone === "good" ? "text-good" : "text-ink";
  const sub = tone === "bad" ? "text-[#991b1b]" : tone === "good" ? "text-[#065f46]" : "text-faint";
  return (
    <div className={`flex-[1_1_100px] rounded-xl border px-3 py-2.5 ${box}`}>
      <b className={`block font-display text-[22px] font-bold ${ink}`}>{value.toLocaleString("en-US")}</b>
      <span className={`text-xs ${sub}`}>{label}</span>
    </div>
  );
}

function Changes({ changes, now }: { changes: ReturnType<typeof useHealthChanges>; now: number }) {
  if (changes.loading) return null;
  if (!changes.previous) {
    return (
      <p className="text-sm text-sub">
        This is the first check, so there is nothing to compare yet. After the next check, you will see what is
        new and what got fixed.
      </p>
    );
  }
  const when = changes.previous.finishedAt ?? changes.previous.createdAt;
  const rows = [
    ...changes.added.map((g) => ({
      key: `new:${g.scope}:${g.kind}`,
      dot: SERIOUS.has(g.severity) ? "#dc2626" : "#f59e0b",
      tag: SERIOUS.has(g.severity) ? "New, serious:" : "New:",
      ink: SERIOUS.has(g.severity) ? "text-bad" : "text-[#92400e]",
      text: g.title,
    })),
    ...changes.fixed.map((g) => ({
      key: `fixed:${g.scope}:${g.kind}`,
      dot: "#10b981",
      tag: "Fixed:",
      ink: "text-good",
      text: g.title,
    })),
  ];
  const shown = rows.slice(0, 5);
  return (
    <div className="flex flex-col gap-2">
      <div className="text-xs font-bold uppercase tracking-[.04em] text-faint">
        Since the last check {dayLabel(when, now).replace(/ at .*/, "")}
      </div>
      {rows.length === 0 ? (
        <p className="text-sm text-sub">No new problems and nothing fixed.</p>
      ) : (
        shown.map((r) => (
          <div key={r.key} className="flex items-start gap-2.5 text-sm text-[#334155]">
            <span className="mt-[7px] h-2 w-2 shrink-0 rounded-full" style={{ background: r.dot }} aria-hidden />
            <span>
              <b className={r.ink}>{r.tag}</b> {r.text}
            </span>
          </div>
        ))
      )}
      {rows.length > shown.length && <div className="text-[13px] text-faint">and {rows.length - shown.length} more</div>}
    </div>
  );
}
