"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Check, Copy, Download, Ticket } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Chip, Page } from "@/components/page";
import { HealthRing } from "@/components/health-ring";
import { healthScore, useSiteHealth, type AuditSummary } from "@/components/site-health";
import { useSiteSuggestions, type SiteSuggestion } from "@/components/suggestions";
import { usePlan } from "@/features/plan/plan";
import { useSiteDesks } from "@/components/agents";
import { Spinner } from "@/components/ui";
import { plainChips } from "@/features/prompt-chips/lib";
import { siteHeader } from "@/lib/current-site";
import { api, useApi } from "@/lib/use-api";
import { cn, formatDate, formatRelative } from "@/lib/utils";
import type { SiteDiscovery, SiteIssueGroup, SiteIssueSeverity, SitePageIssue, SiteRenderStatus } from "@/lib/types";
import { reachHref, reachLabel, type ReachList } from "./reach/lists";

type Area = "find" | "titles" | "links" | "broken" | "browser" | "ai" | "data";

const AREAS: { id: Area; name: string }[] = [
  { id: "find", name: "Google can find your pages" },
  { id: "titles", name: "Titles, headings and text" },
  { id: "links", name: "Links between your pages" },
  { id: "broken", name: "Broken links and dead pages" },
  { id: "browser", name: "Phones, speed and images" },
  { id: "ai", name: "Ready for AI search" },
  { id: "data", name: "Structured data" },
];

const SEVERITY_COLOR: Record<SiteIssueSeverity, string> = {
  p0: "#dc2626",
  p1: "#ef4444",
  p2: "#f59e0b",
  p3: "#94a3b8",
};

const ASK_CHIPS = plainChips([
  "Which problem should I fix first?",
  "Is my site OK on phones?",
  "Write the fix for my developer",
]);

function areaOf(g: SiteIssueGroup): Area {
  const k = g.kind;
  if (k.startsWith("ai-") || k.startsWith("llms-")) return "ai";
  if (k.startsWith("schema-") || k === "no-structured-data" || k.startsWith("home-missing-")) return "data";
  if (k === "broken-internal-link" || k === "sitemap-dead-page" || k === "sitemap-redirect" || k === "soft-404")
    return "broken";
  if (
    k.startsWith("orphan-") ||
    ["deep-page", "internal-nofollow", "missing-breadcrumbs", "nav-gap", "external-links-dense", "facet-trap", "internal-link-to-redirect"].includes(k)
  )
    return "links";
  if (
    k.includes("title") ||
    k.includes("meta-description") ||
    k.includes("h1") ||
    ["heading-hierarchy-skip", "thin-content", "stale-content", "date-inflation"].includes(k)
  )
    return "titles";
  if (g.issueType !== "static" || k.startsWith("image-") || ["missing-viewport", "mixed-content"].includes(k)) return "browser";
  return "find";
}

function areaScore(groups: SiteIssueGroup[], livePages: number): number {
  const summary = {
    run: { id: "", createdAt: "" },
    site: { open: 0, rejected: 0 },
    pages: { open: 0, rejected: 0 },
    openSiteIssues: groups.filter((g) => g.scope === "site"),
    openPageIssues: groups.filter((g) => g.scope === "pages"),
  } satisfies AuditSummary;
  return healthScore(summary, livePages);
}

function scoreColor(score: number): string {
  return score >= 90 ? "#047857" : score >= 75 ? "#4f46e5" : "#b45309";
}

function scoreWord(score: number): string {
  return score >= 90 ? "Great" : score >= 75 ? "Good" : score >= 50 ? "Needs work" : "Poor";
}

export default function SiteHealthPage() {
  const health = useSiteHealth();
  const groups = useApi<SiteIssueGroup[]>("/api/v1/site/technical-seo/groups?state=open");
  const discarded = useApi<SiteIssueGroup[]>("/api/v1/site/technical-seo/groups?state=rejected");
  const [restoring, setRestoring] = useState<string | null>(null);
  const restore = async (g: SiteIssueGroup) => {
    const key = `${g.scope}:${g.kind}`;
    setRestoring(key);
    setProblem(null);
    try {
      await api(g.scope === "site" ? "/api/v1/site/technical-seo/issues" : "/api/v1/site/technical-seo/page-issues", {
        method: "PATCH",
        body: { kind: g.kind, state: "open" },
      });
      await Promise.all([groups.refresh(), discarded.refresh(), suggestions.refresh()]);
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Meelu could not bring this problem back.");
    } finally {
      setRestoring(null);
    }
  };
  const { data: mobile } = useApi<{ status: SiteRenderStatus }>("/api/v1/site/page-renders/status?device=mobile");
  const { audit } = useSiteDesks();
  const { hasDesk } = usePlan();
  const suggestions = useSiteSuggestions();
  const [downloading, setDownloading] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const open = useMemo(() => groups.data ?? [], [groups.data]);
  const unticketed = suggestions.suggestions.filter((s) => s.source === "issue" && !s.ticketUrl);

  const areas = useMemo(
    () =>
      AREAS.map((a) => {
        const inArea = open.filter((g) => areaOf(g) === a.id);
        const worst = [...inArea].sort((x, y) => x.severity.localeCompare(y.severity))[0];
        const pages = inArea.reduce((n, g) => n + (g.scope === "site" ? 0 : g.pages), 0);
        return {
          ...a,
          score: areaScore(inArea, health.livePages),
          note:
            inArea.length === 0
              ? "No problems found"
              : `${inArea.length} problem${inArea.length === 1 ? "" : "s"}${pages ? ` on ${pages.toLocaleString()} page${pages === 1 ? "" : "s"}` : ""}${worst ? ` · worst: ${worst.title.charAt(0).toLowerCase()}${worst.title.slice(1)}` : ""}`,
        };
      }),
    [open, health.livePages],
  );

  const serious = open.filter((g) => g.severity === "p0" || g.severity === "p1").length;
  const worth = open.filter((g) => g.severity === "p2").length;
  const minor = open.filter((g) => g.severity === "p3").length;
  const sorted = [...open].sort((a, b) => a.severity.localeCompare(b.severity) || b.pages - a.pages);

  const nextCheck =
    audit && audit.deskEnabled && audit.lastRun?.finishedAt
      ? new Date(new Date(audit.lastRun.finishedAt).getTime() + audit.everyDays * 86_400_000)
      : null;

  const download = async () => {
    setDownloading(true);
    setProblem(null);
    try {
      const res = await fetch("/api/v1/site/technical-seo/download?state=open", { headers: siteHeader() });
      if (!res.ok) throw new Error("Meelu could not build the CSV.");
      const name = /filename="([^"]+)"/.exec(res.headers.get("content-disposition") ?? "")?.[1] ?? "site-health.csv";
      const href = URL.createObjectURL(await res.blob());
      const link = document.createElement("a");
      link.href = href;
      link.download = name;
      link.click();
      URL.revokeObjectURL(href);
    } catch (e) {
      setProblem(e instanceof Error ? e.message : "Meelu could not build the CSV.");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <PageEnter>
      <Page
        title="Site health"
        subtitle="Meelu reads every page of your site the way Google does, and it checks again on its own every few days without you pressing anything."
        askAction="ask-technical-seo"
        askTitle="Ask Meelu — Site health"
        askChips={ASK_CHIPS}
        askHint="Ask about any problem, or ask which one to fix first."
        wide
      >
        <div className="flex flex-wrap gap-5">
          <section className="flex flex-[1_1_340px] flex-wrap items-center gap-6 rounded-2xl border border-edge bg-panel p-6">
            <HealthRing score={health.score} size={160} />
            <div className="flex-[1_1_160px]">
              <div className="mb-2 text-base font-bold text-ink">
                {health.checkedAt ? `Last check: ${formatRelative(health.checkedAt)}` : "Not checked yet"}
              </div>
              <div className="flex flex-col gap-1.5 text-sub">
                {health.score !== null && <span>{scoreWord(health.score)} overall</span>}
                <span>{health.livePages.toLocaleString()} pages read</span>
                {(mobile?.status.renderedPages ?? 0) > 0 && (
                  <span>{mobile?.status.renderedPages.toLocaleString()} pages also checked on a phone</span>
                )}
                {nextCheck ? (
                  <span>Next check: around {formatDate(nextCheck.toISOString())}</span>
                ) : audit && !audit.deskEnabled && hasDesk("technical-seo") ? (
                  <span>
                    Turn on the Technical SEO desk in{" "}
                    <Link href="/dashboard/settings">Settings</Link> and checks will run on their own.
                  </span>
                ) : null}
              </div>
            </div>
          </section>

          <section className="flex-[2_1_480px] rounded-2xl border border-edge bg-panel p-6">
            <h2 className="mb-4 font-display text-lg font-bold text-ink">How each part is doing</h2>
            {groups.loading && !groups.data ? (
              <Spinner />
            ) : (
              <div className="grid grid-cols-1 gap-x-7 gap-y-[18px] sm:grid-cols-2">
                {areas.map((a) => (
                  <div key={a.id}>
                    <div className="mb-1.5 flex justify-between gap-2">
                      <span className="font-semibold text-ink">{a.name}</span>
                      <span className="font-bold" style={{ color: scoreColor(a.score) }}>
                        {a.score}
                      </span>
                    </div>
                    <div className="h-2 rounded bg-panel2">
                      <div className="h-full rounded" style={{ width: `${a.score}%`, background: scoreColor(a.score) }} />
                    </div>
                    <div className="mt-1 truncate text-xs text-faint" title={a.note}>
                      {a.note}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        <Reach />

        <section className="rounded-2xl border border-edge bg-panel px-5 pb-3 pt-2">
          <div className="flex flex-wrap items-center justify-between gap-3 px-1 py-3">
            <h2 className="font-display text-lg font-bold text-ink">Problems Meelu found</h2>
            <div className="flex flex-wrap gap-2">
              <Chip className="bg-[#fef2f2] text-bad">{serious} serious</Chip>
              <Chip className="bg-[#fffbeb] text-warn">{worth} worth fixing</Chip>
              <Chip>{minor} minor</Chip>
            </div>
            <p className="w-full text-[13px] text-faint">
              Meelu rebuilds this list on every check, so it always shows your site as it is today. Problems you
              fix disappear, and problems you discard move to the list below.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5 px-1 pb-3">
            <button
              type="button"
              disabled={downloading || open.length === 0}
              onClick={() => void download()}
              className="inline-flex min-h-9 items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
            >
              <Download size={15} aria-hidden />
              {downloading ? "Building…" : "Download CSV"}
            </button>
            <button
              type="button"
              disabled={unticketed.length === 0}
              onClick={() => suggestions.raiseTickets(unticketed)}
              className="inline-flex min-h-9 items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
            >
              <Ticket size={15} aria-hidden />
              Raise tickets for all open problems
            </button>
            <span className="text-[13px] text-faint">
              The CSV lists one page with one problem on each row. A ticket goes to your GitHub, Linear or Jira, one for each kind of problem, and Meelu shows it to you before it creates anything.
            </span>
          </div>
          {(problem || groups.error) && <p className="px-1 pb-2 text-sm text-bad">{problem ?? groups.error}</p>}
          {groups.loading && !groups.data ? (
            <Spinner />
          ) : sorted.length === 0 ? (
            <p className="px-1 py-6 text-sub">
              {health.checked ? "There are no open problems right now." : "Meelu has not checked this site yet, but the first check will start on its own soon."}
            </p>
          ) : (
            sorted.map((g) => (
              <IssueRow
                key={`${g.scope}:${g.kind}`}
                group={g}
                suggestion={suggestions.suggestions.find((s) => s.source === "issue" && s.id === `${g.scope}:${g.kind}`) ?? null}
                onFixNow={(s) => void suggestions.fixNow(s)}
                onRaiseTicket={(s) => suggestions.raiseTicket(s)}
                onDiscard={async (s) => {
                  await suggestions.discard(s);
                  await Promise.all([groups.refresh(), discarded.refresh(), suggestions.refresh()]);
                }}
              />
            ))
          )}
        </section>

        {(discarded.data ?? []).length > 0 && (
          <details className="group rounded-2xl border border-edge bg-panel px-5 py-3">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-3 py-1 [&::-webkit-details-marker]:hidden">
              <span className="font-display text-base font-bold text-ink">
                Discarded problems <span className="font-sans text-sm font-normal text-faint">({discarded.data?.length})</span>
              </span>
              <span className="text-sm text-sub group-open:hidden">Show</span>
              <span className="hidden text-sm text-sub group-open:inline">Hide</span>
            </summary>
            <p className="mt-1 text-[13px] text-faint">
              These problems are still on your site, but you chose to ignore them. Restore one to see it in the list above again.
            </p>
            <ul className="mt-2 divide-y divide-edge">
              {(discarded.data ?? []).map((g) => {
                const key = `${g.scope}:${g.kind}`;
                return (
                  <li key={key} className="flex items-center justify-between gap-3 py-3">
                    <div className="min-w-0">
                      <div className="truncate text-[15px] font-semibold text-sub">{g.title}</div>
                      <div className="text-[13px] text-faint">
                        {g.scope === "site" ? "Whole site" : `${g.pages} page${g.pages === 1 ? "" : "s"}`}
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={restoring === key}
                      onClick={() => void restore(g)}
                      className="inline-flex min-h-9 shrink-0 cursor-pointer items-center rounded-[10px] border border-edge2 bg-panel px-3.5 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50"
                    >
                      {restoring === key ? "Restoring…" : "Restore"}
                    </button>
                  </li>
                );
              })}
            </ul>
          </details>
        )}
      </Page>
    </PageEnter>
  );
}

async function pagesFor(group: SiteIssueGroup, limit: number): Promise<string[]> {
  if (group.scope === "site") return group.examples;
  const rows = await api<SitePageIssue[]>(
    `/api/v1/site/technical-seo/page-issues?page=1&page_size=${limit}&state=open&kind=${encodeURIComponent(group.kind)}`,
  );
  return rows.flatMap((r) => (r.url ? [r.url] : []));
}

function IssueRow({
  group,
  suggestion,
  onFixNow,
  onRaiseTicket,
  onDiscard,
}: {
  group: SiteIssueGroup;
  suggestion: SiteSuggestion | null;
  onFixNow: (s: SiteSuggestion) => void;
  onRaiseTicket: (s: SiteSuggestion) => void;
  onDiscard: (s: SiteSuggestion) => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  const [pages, setPages] = useState<string[] | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const title = group.title;
  const ticketUrl = suggestion?.ticketUrl ?? group.ticketUrl ?? null;
  const count = group.scope === "site" ? "Whole site" : `${group.pages.toLocaleString()} page${group.pages === 1 ? "" : "s"}`;

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (next && pages === null) setPages(await pagesFor(group, 50).catch(() => group.examples));
  };

  const copy = async () => {
    const urls = await pagesFor(group, 100).catch(() => group.examples);
    const text = [`${title} (${count})`, `Pages: ${urls.join(", ") || "whole site"}`, group.issue].join(
      "\n",
    );
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="flex items-start gap-1 border-t border-panel2">
      <div
        role="button"
        tabIndex={0}
        aria-expanded={open}
        onClick={() => void toggle()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            void toggle();
          }
        }}
        className="min-w-0 flex-1 cursor-pointer rounded-xl px-1 py-3.5 hover:bg-bg"
      >
        <div className="flex items-start gap-3.5">
          <span className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: SEVERITY_COLOR[group.severity] }} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap justify-between gap-3">
              <span className="text-[15px] font-semibold text-ink">{title}</span>
              <span className="text-[13px] text-faint">
                {ticketUrl ? "Ticket raised · " : ""}
                {count}
              </span>
            </div>
            {!open && <div className="line-clamp-1 text-[13px] text-sub">{group.issue}</div>}
            {open && (
              <div className="mt-3 rounded-xl border border-edge bg-bg p-3.5" onClick={(e) => e.stopPropagation()}>
                <div className="mb-2.5 text-[#334155]">{group.issue}</div>
                <div className="mb-3 text-[13px] text-faint">
                  {pages === null ? (
                    "Loading pages…"
                  ) : pages.length === 0 ? (
                    "This affects the whole site."
                  ) : (
                    <>
                      Pages:{" "}
                      {pages.slice(0, 12).map((u, i) => (
                        <span key={u}>
                          {i > 0 && ", "}
                          <a href={u} target="_blank" rel="noreferrer" className="break-all text-sub hover:text-accent-hi">
                            {u}
                          </a>
                        </span>
                      ))}
                      {group.scope === "pages" && group.pages > 12 && ` and ${(group.pages - 12).toLocaleString()} more (in the CSV)`}
                    </>
                  )}
                </div>
                {ticketUrl && (
                  <p className="mb-3 text-[13px] text-sub">
                    A ticket is open for this problem.{" "}
                    <a href={ticketUrl} target="_blank" rel="noreferrer" className="font-semibold text-accent-hi">
                      Open the ticket
                    </a>
                  </p>
                )}
                {suggestion && (
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onFixNow(suggestion)}
                      className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-50 cursor-pointer"
                    >
                      Fix now
                    </button>
                    {!ticketUrl && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => onRaiseTicket(suggestion)}
                        className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 disabled:opacity-50 cursor-pointer"
                      >
                        Raise ticket
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={async () => {
                        setBusy(true);
                        try {
                          await onDiscard(suggestion);
                        } finally {
                          setBusy(false);
                        }
                      }}
                      className="inline-flex min-h-10 items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2 disabled:opacity-50 cursor-pointer"
                    >
                      Discard
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
          <span className="shrink-0 text-[13px] font-semibold text-accent-hi">{open ? "Hide" : "How to fix"}</span>
        </div>
      </div>
      <button
        type="button"
        onClick={() => void copy()}
        aria-label={copied ? "Copied" : "Copy this problem"}
        title={copied ? "Copied" : "Copy this problem"}
        className={cn(
          "mt-3 rounded-lg p-2 transition-colors cursor-pointer",
          copied ? "text-good" : "text-faint hover:bg-panel2 hover:text-ink",
        )}
      >
        {copied ? <Check size={16} /> : <Copy size={16} />}
      </button>
    </div>
  );
}

interface PageStats {
  pages: number;
  gone: number;
  notInSitemap: number;
  sitemapMissing: number;
}

function Reach() {
  const { data: stats } = useApi<PageStats>("/api/v1/site/pages/stats");
  const { data: discovery } = useApi<SiteDiscovery>("/api/v1/site/pages/discovery");
  if (!stats || !stats.pages) return null;
  const deepFrom = discovery?.deepFrom ?? 4;
  const items: { list: ReachList; n: number; hint: string }[] = [
    { list: "sitemap-dead", n: stats.sitemapMissing, hint: "listed in your sitemap but gone" },
    { list: "broken", n: stats.gone, hint: "return an error" },
    { list: "not-in-sitemap", n: stats.notInSitemap, hint: "missing from your sitemap" },
    ...(discovery
      ? [
          { list: "orphans" as const, n: discovery.orphans, hint: "nothing links to them" },
          { list: "unreachable" as const, n: discovery.unreachable, hint: "cannot be reached from home" },
          { list: "deep" as const, n: discovery.deep, hint: "too far from the home page" },
        ]
      : []),
  ];
  const shown = items.filter((i) => i.n > 0);
  if (shown.length === 0) return null;
  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <h2 className="mb-1 font-display text-lg font-bold text-ink">Pages Google may miss</h2>
      <p className="mb-3 text-[13px] text-sub">These numbers come from the last read of your site, and you can click any number to see the pages.</p>
      <div className="grid grid-cols-[repeat(auto-fit,minmax(180px,1fr))] gap-3">
        {shown.map((i) => (
          <Link
            key={i.list}
            href={reachHref(i.list)}
            className="rounded-xl border border-edge px-3.5 py-3 transition-colors hover:border-accent/40 hover:bg-accent-soft/40"
          >
            <div className="font-display text-2xl font-bold text-ink">{i.n.toLocaleString()}</div>
            <div className="text-[13px] font-semibold text-ink">{reachLabel(i.list, deepFrom)}</div>
            <div className="text-xs text-faint">{i.hint}</div>
          </Link>
        ))}
      </div>
    </section>
  );
}
