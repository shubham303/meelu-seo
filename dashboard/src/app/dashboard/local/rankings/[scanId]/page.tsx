"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Loader2 } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Card, Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import type { LocalScanDetail, LocalScanResult } from "@/lib/types";
import { cn, formatRelative } from "@/lib/utils";
import { useLocalDesk } from "../../local-context";
import { MISS_RANK, POLL_MS, businessKey, isScanActive, pct, rankBucket, rankNumber } from "../../lib";
import { RankLegend, ScanButton, useClientPage } from "../../widgets";

function Tile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-2xl border border-edge bg-panel px-4 py-3">
      <p className="text-[12.5px] text-sub">{label}</p>
      <p className="mt-0.5 text-2xl font-semibold tabular-nums text-ink">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-faint">{hint}</p>}
    </div>
  );
}

interface TopHolder {
  key: string;
  title: string;
  domain?: string | null;
  isOwn: boolean;
  topPoints: number;
  ranks: number[];
}

function topHolders(results: LocalScanResult[]): TopHolder[] {
  const byBusiness = new Map<string, TopHolder>();
  for (const r of results) {
    const key = businessKey(r);
    const entry = byBusiness.get(key) ?? {
      key,
      title: r.title,
      domain: r.domain,
      isOwn: r.isOwn,
      topPoints: 0,
      ranks: [],
    };
    entry.ranks.push(r.rank);
    if (r.rank <= 3) entry.topPoints += 1;
    byBusiness.set(key, entry);
  }
  return [...byBusiness.values()]
    .filter((b) => b.topPoints > 0)
    .sort((a, b) => b.topPoints - a.topPoints || a.title.localeCompare(b.title));
}

export default function LocalScanPage() {
  const { scanId } = useParams<{ scanId: string }>();
  const router = useRouter();
  const { location } = useLocalDesk();
  const { data: scan, loading, error, refresh } = useApi<LocalScanDetail>(`/api/v1/local/scans/${scanId}`);
  const [picked, setPicked] = useState<string | null>(null);
  const running = isScanActive(scan);

  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => void refresh(), POLL_MS);
    return () => window.clearInterval(timer);
  }, [running, refresh]);

  const holders = useMemo(() => topHolders(scan?.results ?? []), [scan]);
  const atPoint = useMemo(() => {
    if (!picked || !scan) return [];
    return scan.results.filter((r) => `${r.row}-${r.col}` === picked).sort((a, b) => a.rank - b.rank);
  }, [picked, scan]);

  if (loading && !scan) return <Spinner />;
  if (error || !scan) return <p className="text-sm text-bad">{error ?? "Not found"}</p>;

  const points = scan.grid * scan.grid;

  return (
    <PageEnter>
      <Link
        href="/dashboard/local/rankings"
        className="mb-3 inline-flex items-center gap-1.5 text-sm text-sub hover:text-ink"
      >
        <ArrowLeft size={14} /> Map rankings
      </Link>
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="font-display text-xl text-ink">{scan.keyword}</h2>
          <p className="mt-0.5 text-xs text-sub">
            {scan.grid}×{scan.grid} grid, {scan.spacingM} m apart
            {scan.finishedAt ? ` · Results from ${formatRelative(scan.finishedAt)}` : ""}
            {scan.fromCache ? " · from cache" : ""}
          </p>
        </div>
        {location && scan.keywordId && !running && (
          <ScanButton
            size="md"
            locationId={location.id}
            keywordId={scan.keywordId}
            grid={location.scanGrid}
            latest={scan}
            onStarted={(res) => router.push(`/dashboard/local/rankings/${res.scan.id}`)}
          />
        )}
      </div>

      {running ? (
        <Card className="flex items-center gap-2 text-sm text-sub">
          <Loader2 size={14} className="animate-spin" />
          {scan.status === "queued" ? "Waiting to start." : "Scanning the grid. This takes a few minutes."}
        </Card>
      ) : scan.status === "error" ? (
        <Card className="text-sm text-bad">{scan.error ?? "The scan failed."}</Card>
      ) : scan.status === "stopped" ? (
        <Card className="text-sm text-sub">The scan was stopped before it finished.</Card>
      ) : (
        <div className="space-y-5">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <Tile label="Top 3 share" value={pct(scan.solv)} hint="points where you rank 1 to 3" />
            <Tile label="Avg rank" value={rankNumber(scan.atrp)} hint={`a point where you are missing counts as ${MISS_RANK}`} />
            <Tile
              label="Rank where found"
              value={rankNumber(scan.arp)}
              hint={`found at ${scan.foundPoints ?? 0} of ${points} points`}
            />
          </div>

          <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <Card>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-ink">Your rank at each point</p>
                <span className="text-xs text-faint">north is up</span>
              </div>
              <div
                className="mx-auto grid max-w-md gap-1.5 rounded-xl bg-panel2 p-3"
                style={{ gridTemplateColumns: `repeat(${scan.grid}, minmax(0, 1fr))` }}
              >
                {Array.from({ length: points }, (_, i) => {
                  const row = Math.floor(i / scan.grid);
                  const col = i % scan.grid;
                  const key = `${row}-${col}`;
                  const rank = scan.ownRanks[i] ?? undefined;
                  const bucket = rankBucket(rank);
                  const centre = row === (scan.grid - 1) / 2 && col === (scan.grid - 1) / 2;
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setPicked(key)}
                      aria-pressed={picked === key}
                      aria-label={`Row ${row + 1}, column ${col + 1}: ${rank ? `rank ${rank}` : "not in top 20"}`}
                      className={cn(
                        "flex aspect-square cursor-pointer items-center justify-center rounded-full border text-xs font-semibold tabular-nums transition-transform hover:scale-105",
                        bucket.className,
                        picked === key && "ring-2 ring-accent ring-offset-2 ring-offset-panel2",
                        centre && "outline outline-2 outline-offset-2 outline-ink/40",
                      )}
                    >
                      {rank ?? "20+"}
                    </button>
                  );
                })}
              </div>
              <div className="mt-3">
                <RankLegend />
              </div>
            </Card>

            <Card className="p-0">
              <div className="border-b border-edge px-4 py-3.5">
                <p className="text-sm font-medium text-ink">Businesses ranked at this point</p>
                {!picked && <p className="text-xs text-faint">Click a point on the grid.</p>}
              </div>
              {picked && (
                <ol className="max-h-[420px] overflow-y-auto">
                  {atPoint.length === 0 ? (
                    <li className="px-4 py-4 text-sm text-sub">No results at this point.</li>
                  ) : (
                    atPoint.map((r) => (
                      <li
                        key={`${r.rank}-${businessKey(r)}`}
                        className={cn(
                          "flex items-start gap-3 border-b border-edge px-4 py-2.5 text-sm last:border-0",
                          r.isOwn && "bg-accent-soft",
                        )}
                      >
                        <span className="w-6 shrink-0 text-right tabular-nums text-sub">{r.rank}</span>
                        <div className="min-w-0">
                          <p className="flex items-center gap-2 font-medium text-ink">
                            {r.title}
                            {r.isOwn && <Badge tone="accent">You</Badge>}
                          </p>
                          <p className="text-xs text-faint">
                            {[r.category, r.rating != null ? `${r.rating.toFixed(1)} · ${r.votes ?? 0} reviews` : null, r.domain]
                              .filter(Boolean)
                              .join(" · ")}
                          </p>
                        </div>
                      </li>
                    ))
                  )}
                </ol>
              )}
            </Card>
          </div>

          <TopHoldersTable holders={holders} points={points} />
        </div>
      )}
    </PageEnter>
  );
}

function TopHoldersTable({ holders, points }: { holders: TopHolder[]; points: number }) {
  const { shown, pager } = useClientPage(holders, 10);
  if (holders.length === 0) return null;
  return (
    <Card className="p-0">
      <div className="border-b border-edge px-4 py-3.5">
        <h3 className="font-display text-lg text-ink">Who holds the top 3 on this map</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[560px] text-sm">
          <thead>
            <tr className="text-left text-xs text-sub">
              <th className="border-b border-edge px-4 py-2.5 font-medium">Business</th>
              <th className="border-b border-edge px-2 py-2.5 font-medium">Points in top 3</th>
              <th className="border-b border-edge px-2 py-2.5 font-medium">Top 3 share</th>
              <th className="border-b border-edge px-4 py-2.5 font-medium">Average rank</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((h) => (
              <tr key={h.key} className={cn(h.isOwn && "bg-accent-soft")}>
                <td className="border-b border-edge px-4 py-2.5">
                  <p className="flex items-center gap-2 font-medium text-ink">
                    {h.title}
                    {h.isOwn && <Badge tone="accent">You</Badge>}
                  </p>
                  {h.domain && <p className="text-xs text-faint">{h.domain}</p>}
                </td>
                <td className="border-b border-edge px-2 py-2.5 tabular-nums">
                  {h.topPoints} of {points}
                </td>
                <td className="border-b border-edge px-2 py-2.5 tabular-nums">{pct(h.topPoints / points)}</td>
                <td className="border-b border-edge px-4 py-2.5 tabular-nums">
                  {(h.ranks.reduce((a, b) => a + b, 0) / h.ranks.length).toFixed(1)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {pager}
    </Card>
  );
}
