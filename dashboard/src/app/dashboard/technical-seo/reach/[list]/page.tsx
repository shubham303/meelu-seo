"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, ChevronLeft, ChevronRight, ExternalLink, FileSearch } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, EmptyState, IconButton, PageHeader, Spinner } from "@/components/ui";
import { usePagedApi, useApi, type Pagination } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import type { SiteDiscovery, SiteDiscoveryPage } from "@/lib/types";
import { REACH_LISTS, reachHint, reachHref, reachLabel, type ReachList } from "../lists";

const PAGE_SIZE = 50;

export default function ReachListPage() {
  const { list: raw } = useParams<{ list: string }>();
  const list = (REACH_LISTS as string[]).includes(raw) ? (raw as ReachList) : null;
  const [page, setPage] = useState(1);
  const { data: discovery } = useApi<SiteDiscovery>("/api/v1/site/pages/discovery");
  const deepFrom = discovery?.deepFrom ?? 4;
  const { data, loading, error } = usePagedApi<SiteDiscoveryPage>(
    list ? `/api/v1/site/pages/reach?list=${list}&page=${page}&pageSize=${PAGE_SIZE}` : null,
  );

  return (
    <PageEnter>
      <Link
        href="/dashboard/technical-seo"
        className="mb-3 inline-flex items-center gap-1 text-xs text-sub hover:text-ink"
      >
        <ArrowLeft size={12} /> Technical SEO
      </Link>
      {!list ? (
        <EmptyState icon={FileSearch} title="No such list" hint="Pick a number on the Health tab of Technical SEO." />
      ) : (
        <>
          <PageHeader title={reachLabel(list, deepFrom)} description={reachHint(list, deepFrom)} />
          <div className="mb-3 flex flex-wrap gap-1">
            {REACH_LISTS.map((key) => (
              <Link
                key={key}
                href={reachHref(key)}
                className={cn(
                  "rounded-md px-2.5 py-1 text-xs transition-colors",
                  key === list ? "bg-accent-soft text-accent" : "text-sub hover:text-ink",
                )}
              >
                {reachLabel(key, deepFrom)}
              </Link>
            ))}
          </div>
          {loading && !data && (
            <div className="flex justify-center py-14">
              <Spinner />
            </div>
          )}
          {error && <p className="text-sm text-bad">{error}</p>}
          {data && data.data.length === 0 && (
            <p className="text-sm text-sub">No pages in this list after the last crawl.</p>
          )}
          {data && data.data.length > 0 && (
            <div className="overflow-hidden rounded-2xl border border-edge bg-panel">
              {data.data.map((p) => (
                <PageRow key={p.id} page={p} />
              ))}
              <Pager pagination={data.pagination} onPage={setPage} />
            </div>
          )}
        </>
      )}
    </PageEnter>
  );
}

function PageRow({ page: p }: { page: SiteDiscoveryPage }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-edge px-4 py-2.5 last:border-b-0">
      <div className="min-w-0">
        <div className="flex min-w-0 items-center gap-2">
          <Link
            href={`/dashboard/technical-seo/pages/${p.id}`}
            className="truncate text-sm text-ink hover:underline"
          >
            {p.title || p.url}
          </Link>
          <a href={p.url} target="_blank" rel="noreferrer" aria-label="Open the page">
            <ExternalLink size={11} className="shrink-0 text-faint hover:text-ink" />
          </a>
        </div>
        {p.title && <p className="truncate text-xs text-faint">{p.url}</p>}
      </div>
      <div className="flex shrink-0 items-center gap-1.5 text-xs">
        {p.pageType && <Badge tone="neutral">{p.pageType}</Badge>}
        {p.status !== undefined && p.status !== null && p.status !== 200 && (
          <Badge tone="warn">{p.status}</Badge>
        )}
        {p.inSitemap ? (
          <Badge tone="neutral">in sitemap</Badge>
        ) : (
          <Badge tone="warn">not in sitemap</Badge>
        )}
        <span className="text-sub">
          {p.inlinks} {p.inlinks === 1 ? "inlink" : "inlinks"}
        </span>
        {p.depth !== undefined && p.depth !== null && (
          <span className="text-sub">· {p.depth} clicks</span>
        )}
      </div>
    </div>
  );
}

function Pager({
  pagination,
  onPage,
}: {
  pagination: Pagination;
  onPage: (page: number) => void;
}) {
  const { page, page_size, total, total_pages, has_prev, has_next } = pagination;
  if (total_pages <= 1) return null;
  const first = (page - 1) * page_size + 1;
  const last = Math.min(page * page_size, total);
  return (
    <div className="flex items-center justify-end gap-2 border-t border-edge px-4 py-2.5 text-xs text-sub">
      <span className="tabular-nums">
        {first}–{last} of {total}
      </span>
      <IconButton
        aria-label="Previous page"
        disabled={!has_prev}
        className="disabled:pointer-events-none disabled:opacity-40"
        onClick={() => onPage(page - 1)}
      >
        <ChevronLeft size={14} />
      </IconButton>
      <span className="tabular-nums">
        {page} / {total_pages}
      </span>
      <IconButton
        aria-label="Next page"
        disabled={!has_next}
        className="disabled:pointer-events-none disabled:opacity-40"
        onClick={() => onPage(page + 1)}
      >
        <ChevronRight size={14} />
      </IconButton>
    </div>
  );
}
