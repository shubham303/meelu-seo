"use client";

import { AlertTriangle, FileText } from "lucide-react";
import Link from "next/link";
import { Stagger } from "@/components/animate";
import { Badge, Card, EmptyState, type BadgeTone } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import type { SiteDiscovery } from "@/lib/types";
import { CrawlButton } from "./crawl-button";
import { reachHref, type ReachList } from "./reach/lists";
import type { Crawl } from "./tracked";

interface Stats {
  pages: number;
  gone: number;
  notInSitemap: number;
  sitemapMissing: number;
  blocked: number;
  serverError: number;
  unreachable: number;
  lastCrawledAt: string | null;
  sitemapUrlCount: number | null;
}

export function Health({ crawl }: { crawl: Crawl }) {
  const { data: stats } = useApi<Stats>("/api/v1/site/pages/stats");
  const { data: discovery } = useApi<SiteDiscovery>("/api/v1/site/pages/discovery");

  if (stats && !stats.pages) {
    return (
      <EmptyState
        icon={FileText}
        title="This website has not been read yet"
        hint={
          "Crawling reads every page your sitemap lists and makes the site searchable. " +
          "It runs in the Meelu app, from your own machine — no agent and no model spend."
        }
        action={<CrawlButton crawl={crawl} />}
      />
    );
  }
  if (!stats) return null;

  const live = stats.pages - stats.gone;
  const sitemapListed = stats.sitemapUrlCount ?? 0;
  const sitemapRead = Math.min(sitemapListed, sitemapListed - stats.sitemapMissing);

  return (
    <div className="space-y-4">
      <p className="text-xs text-faint">
        {stats.lastCrawledAt
          ? `From the crawl ${formatRelative(stats.lastCrawledAt)} · ${live} pages read. The crawl runs in the Meelu app, from your own machine.`
          : "Nothing has been read yet."}
      </p>

      {stats.sitemapMissing > 0 && (
        <Card className="flex gap-2 border-warn/40 bg-warn/5 p-3 text-sm">
          <AlertTriangle className="h-4 w-4 shrink-0 text-warn" />
          <span>
            {stats.sitemapMissing} URL{stats.sitemapMissing === 1 ? "" : "s"} the sitemap lists returned 404
            or 410. A sitemap should only list pages that serve — search engines treat dead entries as a
            quality signal against the whole file.
          </span>
        </Card>
      )}

      {discovery && discovery.live > 0 && !discovery.homeFound && (
        <Card className="flex gap-2 border-warn/40 bg-warn/5 p-3 text-sm">
          <AlertTriangle className="h-4 w-4 shrink-0 text-warn" />
          <span>
            The crawl did not read a home page at the root of this site, so click depth could not be
            measured. Every linked page shows as unreachable until it does.
          </span>
        </Card>
      )}

      <Stagger className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Stat
          list="sitemap-dead"
          count={stats.sitemapMissing}
          label="Sitemap coverage"
          value={sitemapListed ? `${Math.round((sitemapRead / sitemapListed) * 100)}%` : "—"}
          hint={sitemapListed ? `${sitemapRead} of ${sitemapListed} listed pages read` : "no sitemap read yet"}
          tone={sitemapListed && sitemapRead < sitemapListed ? "warn" : "good"}
        />
        <Stat
          list="broken"
          count={stats.gone}
          label="Broken"
          value={stats.gone}
          hint={
            [
              stats.blocked && `${stats.blocked} blocked`,
              stats.serverError && `${stats.serverError} server errors`,
              stats.unreachable && `${stats.unreachable} unreachable`,
            ]
              .filter(Boolean)
              .join(" · ") || "404 or 410 from the site"
          }
          tone={stats.gone > 0 ? "warn" : "good"}
        />
        <Stat
          list="not-in-sitemap"
          count={stats.notInSitemap}
          label="Not in sitemap"
          value={stats.notInSitemap}
          hint="found by following links"
          tone={stats.notInSitemap > 0 ? "warn" : "good"}
        />
        {discovery && (
          <>
            <Stat
              list="orphans"
              count={discovery.orphans}
              label="Orphans"
              value={discovery.orphans}
              hint="nothing links to them"
              tone={discovery.orphans > 0 ? "warn" : "good"}
            />
            <Stat
              list="unreachable"
              count={discovery.unreachable}
              label="Unreachable"
              value={discovery.unreachable}
              hint="linked only from pages home cannot reach"
              tone={discovery.unreachable > 0 ? "warn" : "good"}
            />
            <Stat
              list="deep"
              count={discovery.deep}
              label={`${discovery.deepFrom}+ clicks deep`}
              value={discovery.deep}
              hint="too far from the home page"
              tone={discovery.deep > 0 ? "warn" : "good"}
            />
          </>
        )}
      </Stagger>
    </div>
  );
}

function Stat({
  list,
  count,
  label,
  value,
  hint,
  tone,
}: {
  list: ReachList;
  count: number;
  label: string;
  value: string | number;
  hint?: string;
  tone?: BadgeTone;
}) {
  const body = (
    <>
      <div className="text-xs uppercase tracking-wide text-sub">{label}</div>
      <div className="text-2xl font-semibold">{value}</div>
      {hint && <div className="text-xs text-sub">{tone ? <Badge tone={tone}>{hint}</Badge> : hint}</div>}
    </>
  );
  if (count === 0) return <Card className="space-y-1 stagger-item">{body}</Card>;
  return (
    <Link href={reachHref(list)} className="stagger-item block">
      <Card className="h-full space-y-1 transition-colors hover:border-accent/40 hover:bg-accent-soft/40">
        {body}
      </Card>
    </Link>
  );
}
