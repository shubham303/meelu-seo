"use client";

import Link from "next/link";
import { Fragment, useState } from "react";
import { ArrowLeft, ChevronDown, ChevronLeft, ChevronRight, Copy, Split } from "lucide-react";
import { PageEnter } from "@demo/components/animate";
import {
  Badge,
  type BadgeTone,
  Card,
  EmptyState,
  IconButton,
  Input,
  PageHeader,
  Spinner,
  Tabs,
} from "@demo/components/ui";
import { useApi } from "@demo/lib/use-api";
import * as chips from "@demo/features/prompt-chips/seo";
import { SiteAskButton } from "../../site/site-ask";
import { SEO_ASK, TaskCards } from "../task-cards";
import type {
  CannibalizedQueries,
  CannibalizedQuery,
  DuplicatePage,
  DuplicatePair,
  NearDuplicates,
} from "../types";

type Tab = "search" | "duplicates";

const BASE = "/api/v1/site/seo/cannibalization";

const INDEX_TONE: Record<string, BadgeTone> = {
  indexed: "good",
  "crawled-not-indexed": "warn",
  discovered: "warn",
  excluded: "bad",
  blocked: "bad",
  "unknown-to-google": "bad",
};

function pct(value: number | undefined): string {
  return value === undefined ? "—" : `${Math.round(value * 100)}%`;
}

function num(value: number | undefined, digits = 0): string {
  return value === undefined
    ? "—"
    : value.toLocaleString(undefined, {
        maximumFractionDigits: digits,
        minimumFractionDigits: digits,
      });
}

const QUERY_PAGE = 50;

function path(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname + u.search || "/";
  } catch {
    return url;
  }
}

export default function CannibalizationPage() {
  const [tab, setTab] = useState<Tab>("search");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const term = search.trim();
  const queries = useApi<CannibalizedQueries>(
    `${BASE}/queries?limit=${QUERY_PAGE}&offset=${offset}${term ? `&search=${encodeURIComponent(term)}` : ""}`,
  );
  const duplicates = useApi<NearDuplicates>(`${BASE}/duplicates`);
  const reload = () => {
    void queries.refresh();
    void duplicates.refresh();
  };

  return (
    <PageEnter>
      <Link
        href="/demo/dashboard/seo"
        className="mb-3 inline-flex items-center gap-1.5 text-sm text-sub hover:text-ink"
      >
        <ArrowLeft size={14} /> SEO
      </Link>
      <PageHeader
        title="Cannibalization"
        description="Searches your own pages split between them, and indexable pages that read almost the same. Meelu points them out; you decide what to do with each."
        actions={
          <SiteAskButton
            title="Ask — Cannibalization"
            hint="Ask which page should own a query, or whether two pages repeat each other."
            suggestions={chips.cannibalization()}
            endpoint={SEO_ASK}
            onRan={reload}
          />
        }
      />
      <TaskCards
        title="Start a task"
        chips={chips.cannibalization()}
        onRan={reload}
      />

      <Tabs
        tabs={[
          {
            key: "search",
            label: "In Search Console",
            count: queries.data?.total,
          },
          {
            key: "duplicates",
            label: "Near duplicates",
            count: duplicates.data?.total,
          },
        ]}
        active={tab}
        onChange={(key) => setTab(key as Tab)}
      />

      {tab === "search" ? (
        <Card className="overflow-hidden p-0">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-4">
            <div>
              <h2 className="font-display text-lg text-ink">Split queries</h2>
              <p className="text-xs text-sub">
                {queries.data?.hasData
                  ? `Last ${queries.data.days} days of Search Console, through ${queries.data.lastDay}.`
                  : "From your Search Console data."}
              </p>
            </div>
            <label className="sr-only" htmlFor="find-query">
              Find a query
            </label>
            <Input
              id="find-query"
              type="search"
              className="w-56"
              placeholder="Find a query"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setOffset(0);
              }}
            />
          </div>
          <QueriesBody
            loading={queries.loading && !queries.data}
            error={queries.error}
            data={queries.data}
            offset={offset}
            onOffset={setOffset}
          />
          <p className="border-t border-edge px-4 py-3 text-xs text-sub">
            A query shows here when two or more of your pages each earned at
            least 10% of its impressions. Split is the share of impressions
            that did not go to the top page. Ranked by impressions, how even
            the split is and how high the pages rank.
          </p>
        </Card>
      ) : (
        <Card className="overflow-hidden p-0">
          <div className="border-b border-edge px-4 py-4">
            <h2 className="font-display text-lg text-ink">Near duplicates</h2>
            <p className="text-xs text-sub">
              {duplicates.data
                ? `${num(duplicates.data.pagesChecked)} indexable pages checked, ${num(duplicates.data.pagesEmbedded)} with content to compare.`
                : "Indexable pages with no canonical between them."}
            </p>
          </div>
          <DuplicatesBody
            loading={duplicates.loading && !duplicates.data}
            error={duplicates.error}
            data={duplicates.data}
          />
          <p className="border-t border-edge px-4 py-3 text-xs text-sub">
            Both pages are live, not noindex, and declare no canonical or a
            canonical to themselves. Exact means the same content; near means
            the text reads at least{" "}
            {pct(duplicates.data?.threshold ?? 0.95)} alike.
          </p>
        </Card>
      )}
    </PageEnter>
  );
}

function Loading() {
  return (
    <div className="flex justify-center py-12">
      <Spinner />
    </div>
  );
}

function QueriesBody({
  loading,
  error,
  data,
  offset,
  onOffset,
}: {
  loading: boolean;
  error: string | null;
  data: CannibalizedQueries | null;
  offset: number;
  onOffset: (offset: number) => void;
}) {
  const [open, setOpen] = useState<string | null>(null);
  if (loading) return <Loading />;
  if (error) return <p className="p-4 text-sm text-bad">{error}</p>;
  if (!data) return null;
  if (!data.hasData)
    return (
      <div className="p-4">
        <EmptyState
          icon={Split}
          title="No Search Console data yet"
          hint="Sync Search Console on the Search performance screen to see which queries your pages split."
        />
      </div>
    );
  if (!data.rows.length)
    return (
      <div className="p-4">
        <EmptyState
          icon={Split}
          title="No split queries"
          hint="Each query with real traffic goes mostly to one of your pages."
        />
      </div>
    );

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px] border-collapse text-sm">
        <thead>
          <tr className="text-left text-xs uppercase tracking-wide text-sub">
            <th className="px-4 py-2.5 font-medium">Query</th>
            <th className="px-3 py-2.5 text-right font-medium">Pages</th>
            <th className="px-3 py-2.5 text-right font-medium">Impressions</th>
            <th className="px-3 py-2.5 text-right font-medium">Clicks</th>
            <th className="px-3 py-2.5 text-right font-medium">Position</th>
            <th className="px-4 py-2.5 text-right font-medium">Split</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((q) => (
            <QueryRow
              key={q.query}
              row={q}
              open={open === q.query}
              onToggle={() => setOpen(open === q.query ? null : q.query)}
            />
          ))}
        </tbody>
      </table>
      {data.total > data.rows.length && (
        <div className="flex items-center justify-end gap-2 border-t border-edge px-4 py-2.5 text-xs text-sub">
          <span className="tabular-nums">
            {offset + 1}–{offset + data.rows.length} of {data.total}
          </span>
          <IconButton
            aria-label="Previous page"
            disabled={offset === 0}
            className="disabled:pointer-events-none disabled:opacity-40"
            onClick={() => onOffset(Math.max(0, offset - QUERY_PAGE))}
          >
            <ChevronLeft size={14} />
          </IconButton>
          <IconButton
            aria-label="Next page"
            disabled={offset + data.rows.length >= data.total}
            className="disabled:pointer-events-none disabled:opacity-40"
            onClick={() => onOffset(offset + QUERY_PAGE)}
          >
            <ChevronRight size={14} />
          </IconButton>
        </div>
      )}
    </div>
  );
}

function QueryRow({
  row,
  open,
  onToggle,
}: {
  row: CannibalizedQuery;
  open: boolean;
  onToggle: () => void;
}) {
  return (
    <Fragment>
      <tr
        className="cursor-pointer border-t border-edge hover:bg-panel2"
        onClick={onToggle}
      >
        <td className="px-4 py-3">
          <span className="flex items-center gap-1.5 font-medium text-ink">
            {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            {row.query}
          </span>
        </td>
        <td className="px-3 py-3 text-right tabular-nums">{row.pages.length}</td>
        <td className="px-3 py-3 text-right tabular-nums">
          {num(row.impressions)}
        </td>
        <td className="px-3 py-3 text-right tabular-nums">{num(row.clicks)}</td>
        <td className="px-3 py-3 text-right tabular-nums">
          {num(row.position, 1)}
        </td>
        <td className="px-4 py-3 text-right">
          <Badge tone={row.split >= 0.35 ? "bad" : "warn"}>
            {pct(row.split)}
          </Badge>
        </td>
      </tr>
      {open && (
        <tr className="bg-bg">
          <td colSpan={6} className="px-4 pb-4 pt-1">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-sub">
                  <th className="py-2 pr-3 font-medium">Competing page</th>
                  <th className="py-2 pr-3 text-right font-medium">
                    Impressions
                  </th>
                  <th className="py-2 pr-3 text-right font-medium">Clicks</th>
                  <th className="py-2 pr-3 text-right font-medium">
                    Share of clicks
                  </th>
                  <th className="py-2 text-right font-medium">Position</th>
                </tr>
              </thead>
              <tbody>
                {row.pages.map((p) => (
                  <tr key={p.page} className="border-t border-edge">
                    <td className="py-2 pr-3">
                      <PageLink
                        url={p.page}
                        pageId={p.pageId}
                        title={p.title}
                      />
                    </td>
                    <td className="py-2 pr-3 text-right tabular-nums">
                      {num(p.impressions)}{" "}
                      <span className="text-xs text-faint">
                        {pct(p.impressionShare)}
                      </span>
                    </td>
                    <td className="py-2 pr-3 text-right tabular-nums">
                      {num(p.clicks)}
                    </td>
                    <td className="py-2 pr-3 text-right tabular-nums">
                      {pct(p.clickShare)}
                    </td>
                    <td className="py-2 text-right tabular-nums">
                      {num(p.position, 1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </td>
        </tr>
      )}
    </Fragment>
  );
}

function PageLink({
  url,
  pageId,
  title,
}: {
  url: string;
  pageId?: string;
  title?: string;
}) {
  const label = (
    <>
      <span className="block max-w-96 truncate text-ink">
        {title || path(url)}
      </span>
      <span className="block max-w-96 truncate text-xs text-faint">
        {path(url)}
      </span>
    </>
  );
  return pageId ? (
    <Link
      href={`/demo/dashboard/site/pages/${pageId}`}
      className="block hover:underline"
    >
      {label}
    </Link>
  ) : (
    <span className="block">{label}</span>
  );
}

function DuplicatesBody({
  loading,
  error,
  data,
}: {
  loading: boolean;
  error: string | null;
  data: NearDuplicates | null;
}) {
  if (loading) return <Loading />;
  if (error) return <p className="p-4 text-sm text-bad">{error}</p>;
  if (!data) return null;
  if (!data.rows.length)
    return (
      <div className="p-4">
        <EmptyState
          icon={Copy}
          title="No near duplicates"
          hint={
            data.pagesEmbedded
              ? "No two indexable pages read almost the same."
              : "Crawl the site so Meelu can compare page content."
          }
        />
      </div>
    );

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[820px] border-collapse text-sm">
        <thead>
          <tr className="text-left text-xs uppercase tracking-wide text-sub">
            <th className="px-4 py-2.5 font-medium">Page</th>
            <th className="px-3 py-2.5 font-medium">Looks like</th>
            <th className="px-3 py-2.5 text-right font-medium">Content</th>
            <th className="px-4 py-2.5 text-right font-medium">Title</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((pair) => (
            <PairRow key={`${pair.a.pageId}-${pair.b.pageId}`} pair={pair} />
          ))}
        </tbody>
      </table>
      {data.total > data.rows.length && (
        <p className="border-t border-edge px-4 py-3 text-xs text-sub">
          Showing the top {data.rows.length} of {data.total} pairs.
        </p>
      )}
    </div>
  );
}

function PairRow({ pair }: { pair: DuplicatePair }) {
  return (
    <tr className="border-t border-edge align-top">
      <td className="px-4 py-3">
        <PairSide page={pair.a} />
      </td>
      <td className="px-3 py-3">
        <PairSide page={pair.b} />
      </td>
      <td className="px-3 py-3 text-right">
        {pair.kind === "exact" ? (
          <Badge tone="bad">exact</Badge>
        ) : (
          <span className="tabular-nums text-ink">{pct(pair.similarity)}</span>
        )}
      </td>
      <td className="px-4 py-3 text-right">
        <span className="block tabular-nums text-ink">
          {pct(pair.titleSimilarity)}
        </span>
        {pair.sameH1 && <span className="text-xs text-sub">same H1</span>}
      </td>
    </tr>
  );
}

function PairSide({ page }: { page: DuplicatePage }) {
  const googlePicksOther =
    page.googleCanonical &&
    page.googleCanonical.replace(/\/+$/, "") !== page.url.replace(/\/+$/, "");
  return (
    <div className="flex flex-col gap-1">
      <PageLink url={page.url} pageId={page.pageId} title={page.title} />
      <span className="flex flex-wrap gap-1.5">
        <Badge
          tone={
            page.indexState
              ? (INDEX_TONE[page.indexState] ?? "neutral")
              : "neutral"
          }
        >
          {page.indexState ?? "index not checked"}
        </Badge>
        <Badge tone="neutral">
          {page.canonical === "self" ? "self canonical" : "no canonical"}
        </Badge>
        {googlePicksOther && (
          <span title={page.googleCanonical}>
            <Badge tone="warn">
              Google picks {path(page.googleCanonical ?? "")}
            </Badge>
          </span>
        )}
      </span>
      <span className="text-xs text-faint">
        {num(page.wordCount)} words · {num(page.inlinks)} inlinks
      </span>
    </div>
  );
}
