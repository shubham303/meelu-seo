"use client";

import { useState } from "react";
import Link from "next/link";
import { Check, RotateCcw, X } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Button, Card, Spinner } from "@/components/ui";
import { api, useApi } from "@/lib/use-api";
import type { LocalIssue, LocalKeyword, LocalSummary } from "@/lib/types";
import { cn, formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/local";
import { useLocalDesk, useRefreshOnSync } from "./local-context";
import { SEVERITY_TONE, issueLink, pct, rankNumber } from "./lib";
import { ImportanceBadge, LocalTaskCards, ScanThumb, useClientPage } from "./widgets";

function Tile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-2xl border border-edge bg-panel px-4 py-3">
      <p className="text-[12.5px] text-sub">{label}</p>
      <p className="mt-0.5 text-2xl font-semibold tabular-nums text-ink">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-faint">{hint}</p>}
    </div>
  );
}

function callsHint(summary: LocalSummary): string {
  if (summary.callsRecent == null) return "no calls data yet";
  if (summary.callsPrevious == null) return "last 28 days";
  const diff = summary.callsRecent - summary.callsPrevious;
  const sign = diff > 0 ? "+" : "";
  return `last 28 days · ${sign}${diff} vs the 28 before`;
}

export default function LocalOverviewPage() {
  const { location } = useLocalDesk();
  const id = location?.id;
  const summary = useApi<LocalSummary>(id ? `/api/v1/local/locations/${id}/summary` : null);
  const issues = useApi<LocalIssue[]>(id ? `/api/v1/local/locations/${id}/issues` : null);
  const keywords = useApi<LocalKeyword[]>(id ? `/api/v1/local/locations/${id}/keywords` : null);
  const refreshAll = async () => {
    await Promise.all([summary.refresh(), issues.refresh(), keywords.refresh()]);
  };
  useRefreshOnSync(summary.refresh, issues.refresh, keywords.refresh);

  const s = summary.data;

  return (
    <PageEnter>
      {!s ? (
        summary.error ? <p className="text-sm text-bad">{summary.error}</p> : <Spinner />
      ) : (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          <Tile
            label="Top 3 share"
            value={pct(s.solv)}
            hint={s.lastScanAt ? `scanned ${formatRelative(s.lastScanAt)}` : "no scan yet"}
          />
          <Tile
            label="Rating"
            value={s.rating != null ? s.rating.toFixed(1) : "—"}
            hint={`${s.reviews} review${s.reviews === 1 ? "" : "s"}`}
          />
          <Tile label="Calls" value={s.callsRecent != null ? String(s.callsRecent) : "—"} hint={callsHint(s)} />
          <Tile
            label="Reviews without a reply"
            value={String(s.unansweredReviews)}
            hint={s.negativeUnanswered ? `${s.negativeUnanswered} with 1 or 2 stars` : "none with 1 or 2 stars"}
          />
          <Tile label="Google changes unseen" value={String(s.googleChangesUnseen)} />
        </div>
      )}

      <IssuesCard issues={issues.data} loading={issues.loading} onChanged={refreshAll} />
      <SearchesCard keywords={keywords.data} loading={keywords.loading} />
      <LocalTaskCards title="Ask Meelu" chips={chips.overview()} onRan={() => void refreshAll()} />
    </PageEnter>
  );
}

function IssuesCard({
  issues,
  loading,
  onChanged,
}: {
  issues: LocalIssue[] | null;
  loading: boolean;
  onChanged: () => Promise<void>;
}) {
  const [showDismissed, setShowDismissed] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const rows = issues ?? [];
  const open = rows.filter((i) => i.state === "open");
  const dismissed = rows.filter((i) => i.state === "dismissed");
  const shown = showDismissed ? dismissed : open;

  const setState = async (issue: LocalIssue, state: "open" | "dismissed") => {
    setBusy(issue.id);
    setError(null);
    try {
      await api(`/api/v1/local/issues/${issue.id}`, { method: "PATCH", body: { state } });
      await onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The change did not save.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <Card className="mt-5 p-0">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-3.5">
        <div>
          <h2 className="font-display text-lg text-ink">Needs a look</h2>
          <p className="text-xs text-faint">Checked on every profile sync</p>
        </div>
        {dismissed.length > 0 && (
          <Button size="sm" variant="ghost" onClick={() => setShowDismissed(!showDismissed)}>
            {showDismissed ? "Show open" : `Show dismissed (${dismissed.length})`}
          </Button>
        )}
      </div>
      {error && <p className="px-4 pt-3 text-sm text-bad">{error}</p>}
      {loading && !issues ? (
        <Spinner className="py-8" />
      ) : shown.length === 0 ? (
        <p className="flex items-center gap-2 px-4 py-5 text-sm text-sub">
          <Check size={14} className="text-good" />
          {showDismissed ? "Nothing dismissed." : "Nothing needs a look right now."}
        </p>
      ) : (
        <ul>
          {shown.map((issue) => {
            const link = issueLink(issue.kind);
            return (
              <li
                key={issue.id}
                className={cn(
                  "flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-3 last:border-0",
                  showDismissed && "opacity-70",
                )}
              >
                <div className="flex min-w-0 items-start gap-2.5">
                  <Badge tone={SEVERITY_TONE[issue.severity]}>{issue.severity}</Badge>
                  <div className="min-w-0">
                    <p className="text-sm text-ink">{issue.detail}</p>
                    <p className="text-xs text-faint">First seen {formatRelative(issue.firstSeenAt)}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Link href={link.href} className="text-xs text-accent hover:underline">
                    Open {link.label}
                  </Link>
                  {showDismissed ? (
                    <Button size="sm" variant="ghost" disabled={busy === issue.id} onClick={() => void setState(issue, "open")}>
                      <RotateCcw size={12} /> Restore
                    </Button>
                  ) : (
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={busy === issue.id}
                      onClick={() => void setState(issue, "dismissed")}
                    >
                      <X size={12} /> Dismiss
                    </Button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}

function SearchesCard({ keywords, loading }: { keywords: LocalKeyword[] | null; loading: boolean }) {
  const rows = keywords ?? [];
  const { shown, pager } = useClientPage(rows, 10);
  return (
    <Card className="mt-5 p-0">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-3.5">
        <h2 className="font-display text-lg text-ink">Searches</h2>
        <Link href="/dashboard/local/rankings" className="text-xs text-accent hover:underline">
          Map rankings
        </Link>
      </div>
      {loading && !keywords ? (
        <Spinner className="py-8" />
      ) : rows.length === 0 ? (
        <p className="px-4 py-5 text-sm text-sub">
          No searches tracked yet. Ask Meelu to suggest the searches customers type into Google Maps.
        </p>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-sm">
              <thead>
                <tr className="text-left text-xs text-sub">
                  <th className="border-b border-edge px-4 py-2.5 font-medium">Search</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">Importance</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">Map</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">Top 3 share</th>
                  <th className="border-b border-edge px-2 py-2.5 font-medium">Average rank</th>
                  <th className="border-b border-edge px-4 py-2.5 font-medium">Scanned</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((k) => {
                  const scan = k.latestScan;
                  const done = scan?.status === "done" ? scan : null;
                  return (
                    <tr key={k.id} className={cn("hover:bg-panel2/60", !k.enabled && "opacity-60")}>
                      <td className="border-b border-edge px-4 py-2.5 font-medium text-ink">
                        {done ? (
                          <Link href={`/dashboard/local/rankings/${done.id}`} className="hover:text-accent">
                            {k.text}
                          </Link>
                        ) : (
                          k.text
                        )}
                      </td>
                      <td className="border-b border-edge px-2 py-2.5">
                        <ImportanceBadge importance={k.importance} />
                      </td>
                      <td className="border-b border-edge px-2 py-1.5">
                        {done ? <ScanThumb scan={done} /> : <span className="text-faint">—</span>}
                      </td>
                      <td className="border-b border-edge px-2 py-2.5 tabular-nums">{done ? pct(done.solv) : "—"}</td>
                      <td className="border-b border-edge px-2 py-2.5 tabular-nums">
                        {done ? rankNumber(done.atrp) : "—"}
                      </td>
                      <td className="whitespace-nowrap border-b border-edge px-4 py-2.5 text-sub">
                        {scan
                          ? scan.status === "done"
                            ? formatRelative(scan.finishedAt ?? scan.startedAt)
                            : scan.status === "error"
                              ? "Scan failed"
                              : scan.status === "stopped"
                                ? "Stopped"
                                : "Scanning"
                          : "Not scanned"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {pager}
        </>
      )}
    </Card>
  );
}
