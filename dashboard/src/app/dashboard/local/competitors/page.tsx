"use client";

import { PageEnter } from "@/components/animate";
import { Card, Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import type { LocalCompetitor } from "@/lib/types";
import * as chips from "@/features/prompt-chips/local";
import { useLocalDesk, useRefreshOnSync } from "../local-context";
import { businessKey, pct, rankNumber } from "../lib";
import { LocalTaskCards, useClientPage } from "../widgets";

export default function LocalCompetitorsPage() {
  const { location } = useLocalDesk();
  const id = location?.id;
  const competitors = useApi<LocalCompetitor[]>(id ? `/api/v1/local/locations/${id}/competitors` : null);
  useRefreshOnSync(competitors.refresh);
  const rows = competitors.data ?? [];
  const { shown, pager } = useClientPage(rows, 15);

  return (
    <PageEnter>
      <Card className="p-0">
        <div className="border-b border-edge px-4 py-3.5">
          <h2 className="font-display text-lg text-ink">Businesses on your maps</h2>
          <p className="text-xs text-faint">From the latest finished scan of each search.</p>
        </div>
        {competitors.loading && !competitors.data ? (
          <Spinner className="py-8" />
        ) : competitors.error && !competitors.data ? (
          <p className="px-4 py-5 text-sm text-bad">{competitors.error}</p>
        ) : rows.length === 0 ? (
          <p className="px-4 py-5 text-sm text-sub">
            No scans yet. Scan a search on Map rankings to see who shows next to you.
          </p>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[860px] text-sm">
                <thead>
                  <tr className="text-left text-xs text-sub">
                    <th className="border-b border-edge px-4 py-2.5 font-medium">Business</th>
                    <th className="border-b border-edge px-2 py-2.5 font-medium">Category</th>
                    <th className="border-b border-edge px-2 py-2.5 font-medium">Rating</th>
                    <th className="border-b border-edge px-2 py-2.5 font-medium">Points above you</th>
                    <th className="border-b border-edge px-2 py-2.5 font-medium">Top 3 share</th>
                    <th className="border-b border-edge px-2 py-2.5 font-medium">Average rank</th>
                    <th className="border-b border-edge px-4 py-2.5 font-medium">Searches</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map((c) => (
                    <tr key={businessKey(c)} className="hover:bg-panel2/60">
                      <td className="border-b border-edge px-4 py-2.5">
                        <p className="font-medium text-ink">{c.title}</p>
                        {c.domain && <p className="text-xs text-faint">{c.domain}</p>}
                      </td>
                      <td className="border-b border-edge px-2 py-2.5 text-sub">{c.category ?? "—"}</td>
                      <td className="whitespace-nowrap border-b border-edge px-2 py-2.5 tabular-nums text-sub">
                        {c.rating != null ? `${c.rating.toFixed(1)} · ${c.votes ?? 0}` : "—"}
                      </td>
                      <td className="border-b border-edge px-2 py-2.5 tabular-nums">
                        {c.pointsAboveYou} of {c.pointsSeen}
                      </td>
                      <td className="border-b border-edge px-2 py-2.5 tabular-nums">{pct(c.topThreeShare)}</td>
                      <td className="border-b border-edge px-2 py-2.5 tabular-nums">{rankNumber(c.averageRank)}</td>
                      <td className="max-w-[240px] border-b border-edge px-4 py-2.5 text-xs text-sub">
                        {c.keywords.join(", ")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {pager}
          </>
        )}
      </Card>
      <LocalTaskCards title="Ask Meelu" chips={chips.competitors()} />
    </PageEnter>
  );
}
