"use client";

import Link from "next/link";
import { CalendarDays, Check, Clock } from "lucide-react";
import { NEED_LABEL, type AgentNeed, type AgentRun } from "@/components/agents";
import type { useSiteHealth } from "@/components/site-health";
import { Spinner } from "@/components/ui";
import type { SiteProfile } from "@/lib/types";
import { cn, formatRelative } from "@/lib/utils";
import type { CrawlStatus } from "./health";
import { DAY_MS, firstSentence, nameList, plural, type HomeAgent } from "./lib";

const HISTORY_DAYS: Record<string, number> = { not_enough_history: 56 };

function needOf(reason: string | null | undefined): AgentNeed | null {
  if (!reason?.startsWith("needs_")) return null;
  const need = reason.slice("needs_".length) as AgentNeed;
  return need in NEED_LABEL ? need : null;
}

function short(text: string): string {
  const s = firstSentence(text);
  return s.length > 140 ? `${s.slice(0, 137).trimEnd()}…` : s;
}

export function AgentsStrip({
  runs,
  loading,
  error,
  agents,
  previousVisit,
  addedAt,
}: {
  runs: AgentRun[] | null;
  loading: boolean;
  error: string | null;
  agents: Map<string, HomeAgent>;
  previousVisit: string | null;
  addedAt: string;
}) {
  const nameOf = (key: string) => agents.get(key)?.name ?? key;
  const since = previousVisit ?? addedAt;
  const entries = (runs ?? [])
    .filter((r) => {
      if (!agents.has(r.agentKey)) return false;
      if (r.status === "running") return true;
      const at = r.finishedAt ?? r.createdAt;
      if (at <= since) return false;
      return r.status === "done" || (r.status === "skipped" && needOf(r.skipReason) !== null);
    })
    .map((r) => {
      const name = nameOf(r.agentKey);
      if (r.status === "running") return { id: r.id, text: `${name} is working now`, color: "#4f46e5", live: true };
      if (r.status === "skipped") {
        return { id: r.id, text: `${name} waits for ${NEED_LABEL[needOf(r.skipReason)!]}`, color: "#f59e0b", live: false };
      }
      return {
        id: r.id,
        text: r.summary ? `${name}: ${short(r.summary)}` : `${name} finished its check`,
        color: "#10b981",
        live: false,
      };
    });

  const label = previousVisit
    ? `Since your last visit ${formatRelative(previousVisit)}`
    : `Since you added the site ${formatRelative(addedAt)}`;

  return (
    <section aria-label="What your agents did" className="flex flex-col gap-2">
      <div className="flex flex-wrap items-baseline justify-between gap-2.5">
        <div className="text-xs font-bold uppercase tracking-[.04em] text-faint">{label}</div>
        <Link href="/dashboard/settings?tab=desks" className="text-[13px] font-semibold text-accent-hi">
          All agents
        </Link>
      </div>
      {loading && !runs ? (
        <Spinner className="py-4" />
      ) : error && !runs ? (
        <p className="text-sm text-bad">{error}</p>
      ) : entries.length === 0 ? (
        <div className="rounded-[14px] border border-edge bg-panel px-4 py-3 text-[13px] text-sub">
          No agent has finished a run since then, because each one runs on its own schedule.
        </div>
      ) : (
        <div className="flex gap-[22px] overflow-x-auto whitespace-nowrap rounded-[14px] border border-edge bg-panel px-4 py-3 text-[13px] text-sub">
          {entries.map((e) => (
            <span key={e.id} className="inline-flex max-w-[460px] items-center gap-2" title={e.text}>
              <span
                className={cn("h-2 w-2 shrink-0 rounded-full", e.live && "animate-pulse")}
                style={{ background: e.color }}
                aria-hidden
              />
              <span className="truncate">{e.text}</span>
            </span>
          ))}
        </div>
      )}
    </section>
  );
}

export function WaitingForHistory({ agents, addedAt, now }: { agents: HomeAgent[]; addedAt: string; now: number }) {
  const waiting = agents.filter(
    (a) => a.lastRun?.status === "skipped" && a.lastRun.skipReason && a.lastRun.skipReason in HISTORY_DAYS,
  );
  if (waiting.length === 0) return null;
  return (
    <section aria-label="Agents waiting for more history" className="flex flex-col gap-2">
      <h2 className="font-display text-[17px] font-bold text-ink">Waiting for more history</h2>
      <p className="text-sm text-sub">
        Some agents compare one week with another, so they need several weeks of daily data first. They will start on their own.
      </p>
      {waiting.map((a) => {
        const days = HISTORY_DAYS[a.lastRun!.skipReason!];
        const at = Math.max(new Date(addedAt).getTime() + days * DAY_MS, now + DAY_MS);
        return (
          <div key={a.key} className="flex items-start gap-3 rounded-xl border border-edge bg-panel px-3.5 py-3">
            <CalendarDays size={18} className="mt-0.5 shrink-0 text-faint" aria-hidden />
            <div className="min-w-0 flex-1 text-sm text-ink">
              <b>{a.name}</b>
              {a.job ? `: ${a.job.replace(/\.$/, "")}.` : "."} It needs about {Math.round(days / 7)} weeks of daily
              visits or Google clicks.
            </div>
            <span className="shrink-0 rounded-full bg-panel2 px-2.5 text-xs font-semibold leading-5 text-[#334155]">
              First run around {new Date(at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
            </span>
          </div>
        );
      })}
    </section>
  );
}

type RowState = "done" | "running" | "waiting";

export function FirstLook({
  site,
  crawl,
  health,
  runs,
  agents,
}: {
  site: SiteProfile;
  crawl: CrawlStatus | null;
  health: ReturnType<typeof useSiteHealth>;
  runs: AgentRun[] | null;
  agents: HomeAgent[];
}) {
  const read = !!site.summary;
  const crawlFailed = crawl?.state === "failed";
  const crawled = !!crawl && !crawl.active && crawl.pages > 0 && (crawl.lastCrawlComplete || !!crawl.lastCrawledAt);
  const scored = health.score !== null;
  const active = (runs ?? []).filter(
    (r) => (r.status === "running" || r.status === "queued") && agents.some((a) => a.key === r.agentKey),
  );
  const nameOf = (key: string) => agents.find((a) => a.key === key)?.name ?? key;
  const waitFor = (["search_console", "analytics", "business_profile"] as AgentNeed[])
    .map((need) => ({ need, names: agents.filter((a) => a.missing.includes(need)).map((a) => a.name) }))
    .filter((w) => w.names.length > 0)
    .map((w) => `${nameList(w.names, 1)} ${w.names.length === 1 ? "waits" : "wait"} for ${NEED_LABEL[w.need]}.`);

  const rows: { name: string; state: RowState; text: string }[] = [
    {
      name: "Reading the site",
      state: read ? "done" : "running",
      text: read
        ? `${firstSentence(site.summary)}${site.sitemapUrlCount ? ` Found a sitemap with ${plural(site.sitemapUrlCount, "page")}.` : ""}`
        : "Reading your homepage and sitemap…",
    },
    {
      name: "Checking pages",
      state: crawled ? "done" : crawl?.active ? "running" : "waiting",
      text: crawled
        ? `Meelu checked ${plural(crawl!.pages, "page")} and read them the way Google does.`
        : crawl?.active
          ? `Checked ${crawl.fetched.toLocaleString("en-US")} of ${Math.max(crawl.discovered, crawl.fetched).toLocaleString("en-US")} pages…`
          : crawlFailed
            ? "The first page check stopped, so Meelu will try again on the next run."
            : "Starts in a moment",
    },
    {
      name: "First site health score",
      state: scored ? "done" : crawled ? "running" : "waiting",
      text: scored
        ? `${health.score} out of 100 · ${plural(health.problems, "problem")}, ${health.serious} serious`
        : crawled
          ? "Meelu is scoring the results…"
          : "Starts once Meelu has checked every page",
    },
    {
      name: "Agents queued to run next",
      state: active.length > 0 ? "running" : "waiting",
      text: [
        active.length > 0
          ? `${nameList(active.map((r) => nameOf(r.agentKey)))} ${active.length === 1 ? "is" : "are"} running or queued now.`
          : "Your agents start after the first page check.",
        ...waitFor,
      ].join(" "),
    },
  ];
  const doneCount = rows.filter((r) => r.state === "done").length;
  const pct = Math.round(((doneCount + rows.filter((r) => r.state === "running").length * 0.4) / rows.length) * 100);

  return (
    <>
      <section
        aria-label="First look"
        className="flex flex-col gap-2.5 rounded-2xl border border-edge bg-panel px-[22px] py-5"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-2.5">
          <h2 className="font-display text-lg font-bold text-ink">First look</h2>
          <span className="text-[13px] text-faint">
            {scored ? "Meelu has checked your pages, and the other agents start next." : "This takes a few minutes for most sites"}
          </span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-[3px] bg-[#e0e7ff]" aria-hidden>
          <i className="block h-full bg-accent transition-[width] duration-400" style={{ width: `${pct}%` }} />
        </div>
        {rows.map((r, i) => (
          <div key={r.name} className={cn("flex items-start gap-3 py-2.5", i > 0 && "border-t border-panel2")}>
            <span
              className={cn(
                "flex h-[26px] w-[26px] shrink-0 items-center justify-center rounded-full",
                r.state === "done" ? "bg-[#d1fae5]" : r.state === "running" ? "bg-accent-soft" : "bg-panel2",
              )}
            >
              {r.state === "done" ? (
                <Check size={14} strokeWidth={3} className="text-good" aria-hidden />
              ) : r.state === "running" ? (
                <span className="h-3.5 w-3.5 animate-spin rounded-full border-[2.5px] border-[#c7d2fe] border-t-accent" />
              ) : (
                <span className="h-2 w-2 rounded-full bg-[#94a3b8]" />
              )}
            </span>
            <div className="min-w-0 flex-1">
              <div className="font-semibold text-ink">{r.name}</div>
              <div
                className={cn(
                  "text-[13px]",
                  r.state === "done" ? "text-good" : r.state === "running" ? "text-accent-hi" : "text-faint",
                )}
              >
                {r.text}
              </div>
            </div>
          </div>
        ))}
      </section>
      <div className="flex items-start gap-3.5 rounded-2xl border border-edge bg-panel px-[22px] py-[18px]">
        <Clock size={22} className="mt-0.5 shrink-0 text-accent" aria-hidden />
        <div>
          <div className="text-base font-semibold text-ink">
            Your first brief will be ready after the first checks, which usually take less than an hour.
          </div>
          <div className="mt-0.5 text-sub">
            You can close this page while your agents keep working, and the brief will be waiting here for you.
          </div>
        </div>
      </div>
    </>
  );
}
