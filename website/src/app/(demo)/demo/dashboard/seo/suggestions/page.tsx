"use client";

import Link from "next/link";
import { useState } from "react";
import {
  ArrowLeft,
  Check,
  ChevronLeft,
  ChevronRight,
  FileText,
  Lightbulb,
  Trash2,
  X,
} from "lucide-react";
import { PageEnter } from "@demo/components/animate";
import {
  Badge,
  type BadgeTone,
  Button,
  Card,
  ConfirmDelete,
  EmptyState,
  Field,
  IconButton,
  Input,
  Modal,
  PageHeader,
  Spinner,
  Textarea,
} from "@demo/components/ui";
import { api, usePagedApi, type Pagination } from "@demo/lib/use-api";
import { cn, formatDate } from "@demo/lib/utils";
import * as chips from "@demo/features/prompt-chips/seo";
import { SiteAskButton } from "../../site/site-ask";
import { SEO_ASK } from "../task-cards";
import type { SeoSuggestion, SeoSuggestionState } from "../types";

type Filter = SeoSuggestionState | "all";

const FILTERS: Array<{ key: Filter; label: string }> = [
  { key: "open", label: "Open" },
  { key: "approved", label: "Approved" },
  { key: "done", label: "Done" },
  { key: "rejected", label: "Rejected" },
  { key: "all", label: "All" },
];

const PRIORITY_TONE: Record<string, BadgeTone> = {
  p0: "bad",
  p1: "warn",
  p2: "accent",
  p3: "neutral",
};

const STATE_TONE: Record<SeoSuggestionState, BadgeTone> = {
  open: "accent",
  approved: "good",
  done: "neutral",
  rejected: "bad",
};

const PAGE_SIZE = 25;

export default function SeoSuggestionsPage() {
  const [filter, setFilter] = useState<Filter>("open");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const state = filter === "all" ? "" : `&state=${filter}`;
  const term = search.trim()
    ? `&search=${encodeURIComponent(search.trim())}`
    : "";
  const suggestions = usePagedApi<SeoSuggestion>(
    `/api/v1/site/seo/suggestions?page=${page}&page_size=${PAGE_SIZE}${state}${term}`,
  );
  const reload = () => {
    if (page > 1 && (suggestions.data?.data.length ?? 0) <= 1) setPage(page - 1);
    else void suggestions.refresh();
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
        title="Suggestions"
        description="What Meelu suggests for your search presence, with the data behind each one. Approve what you will act on, reject what does not fit."
        actions={
          <SiteAskButton
            title="Ask — SEO"
            hint="Ask about clusters, search performance, competitors or tracked keywords."
            suggestions={chips.desk()}
            endpoint={SEO_ASK}
            promptSurface="seo"
            onRan={reload}
          />
        }
      />

      <Card className="overflow-hidden p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-4">
          <h2 className="font-display text-lg text-ink">Suggestions</h2>
          <div className="flex flex-wrap items-center gap-2">
            <label className="sr-only" htmlFor="suggestion-search">
              Search suggestions
            </label>
            <Input
              id="suggestion-search"
              type="search"
              className="w-56"
              placeholder="Search a title, page or keyword"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
            {FILTERS.map((f) => (
              <button
                key={f.key}
                type="button"
                onClick={() => {
                  setFilter(f.key);
                  setPage(1);
                }}
                className={cn(
                  "rounded-full border px-3 py-1.5 text-xs transition-colors",
                  filter === f.key
                    ? "border-accent bg-accent text-white"
                    : "border-edge bg-panel text-ink hover:bg-panel2",
                )}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>
        {suggestions.loading && !suggestions.data ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : suggestions.error ? (
          <p className="px-4 py-6 text-sm text-bad">{suggestions.error}</p>
        ) : (
          <SuggestionList
            rows={suggestions.data?.data ?? []}
            onChanged={reload}
          />
        )}
        {suggestions.data && (
          <Pager pagination={suggestions.data.pagination} onPage={setPage} />
        )}
      </Card>
    </PageEnter>
  );
}

function SuggestionList({
  rows,
  onChanged,
}: {
  rows: SeoSuggestion[];
  onChanged: () => void;
}) {
  const [rejecting, setRejecting] = useState<SeoSuggestion | null>(null);
  const [deleting, setDeleting] = useState<SeoSuggestion | null>(null);
  const [error, setError] = useState<string | null>(null);

  const setState = async (s: SeoSuggestion, state: SeoSuggestionState) => {
    setError(null);
    try {
      await api(`/api/v1/site/seo/suggestions/${s.id}`, {
        method: "PATCH",
        body: { state },
      });
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  if (!rows.length) {
    return (
      <div className="p-4">
        <EmptyState
          icon={Lightbulb}
          title="No suggestions here"
          hint="Ask Meelu on the SEO desk what to work on next. Each suggestion it makes lands here with its evidence for you to approve or reject."
        />
      </div>
    );
  }

  return (
    <div>
      {error && <p className="px-4 pt-3 text-sm text-bad">{error}</p>}
      <ul>
        {rows.map((s) => (
          <li key={s.id} className="border-t border-edge px-4 py-4 first:border-t-0">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 flex-1">
                <div className="mb-1 flex flex-wrap items-center gap-2">
                  <Badge tone={PRIORITY_TONE[s.priority]}>
                    {s.priority.toUpperCase()}
                  </Badge>
                  <Badge tone={STATE_TONE[s.state]}>{s.state}</Badge>
                  <span className="font-medium text-ink">{s.title}</span>
                </div>
                <p className="whitespace-pre-line text-sm text-ink">
                  {s.suggestion}
                </p>
                <details className="mt-2 text-sm">
                  <summary className="cursor-pointer text-xs text-sub hover:text-ink">
                    Evidence
                  </summary>
                  <p className="mt-1.5 whitespace-pre-line text-sub">
                    {s.evidence}
                  </p>
                </details>
                {(s.keyword || s.urls.length > 0) && (
                  <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
                    {s.keyword && (
                      <span className="rounded-full border border-edge bg-bg px-2.5 py-0.5 text-ink">
                        {s.keyword}
                      </span>
                    )}
                    {s.urls.map((u) => (
                      <a
                        key={u}
                        href={u}
                        target="_blank"
                        rel="noreferrer"
                        className="max-w-80 truncate text-sub hover:text-accent"
                      >
                        {u}
                      </a>
                    ))}
                  </div>
                )}
                {s.state === "rejected" && s.rejectionReason && (
                  <p className="mt-2 text-xs text-bad">
                    Rejected: {s.rejectionReason}
                  </p>
                )}
                <p className="mt-2 flex flex-wrap items-center gap-3 text-xs text-faint">
                  <span>{formatDate(s.createdAt)}</span>
                  {s.reportId && (
                    <Link
                      href={`/demo/dashboard/reports/${s.reportId}`}
                      className="inline-flex items-center gap-1 text-accent hover:underline"
                    >
                      <FileText size={12} /> Report
                    </Link>
                  )}
                </p>
              </div>
              <span className="flex items-center gap-1.5">
                {s.state === "open" && (
                  <>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => void setState(s, "approved")}
                    >
                      <Check size={13} /> Approve
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setRejecting(s)}
                    >
                      <X size={13} /> Reject
                    </Button>
                  </>
                )}
                {s.state === "approved" && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void setState(s, "done")}
                  >
                    Mark done
                  </Button>
                )}
                {s.state !== "open" && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => void setState(s, "open")}
                  >
                    Reopen
                  </Button>
                )}
                <IconButton
                  aria-label="Delete suggestion"
                  title="Delete suggestion"
                  className="hover:text-bad"
                  onClick={() => setDeleting(s)}
                >
                  <Trash2 size={13} />
                </IconButton>
              </span>
            </div>
          </li>
        ))}
      </ul>
      <RejectModal
        suggestion={rejecting}
        onClose={() => setRejecting(null)}
        onRejected={() => {
          setRejecting(null);
          onChanged();
        }}
      />
      <ConfirmDelete
        open={deleting !== null}
        onClose={() => setDeleting(null)}
        what={`the suggestion "${deleting?.title ?? ""}"`}
        onConfirm={async () => {
          if (!deleting) return;
          await api(`/api/v1/site/seo/suggestions/${deleting.id}`, {
            method: "DELETE",
          });
          setDeleting(null);
          onChanged();
        }}
      />
    </div>
  );
}

function RejectModal({
  suggestion,
  onClose,
  onRejected,
}: {
  suggestion: SeoSuggestion | null;
  onClose: () => void;
  onRejected: () => void;
}) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const close = () => {
    setReason("");
    setError(null);
    onClose();
  };

  const reject = async () => {
    if (!suggestion) return;
    setBusy(true);
    setError(null);
    try {
      await api(`/api/v1/site/seo/suggestions/${suggestion.id}`, {
        method: "PATCH",
        body: { state: "rejected", rejectionReason: reason.trim() || null },
      });
      setReason("");
      onRejected();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={suggestion !== null} onClose={close} title="Reject suggestion">
      <p className="mb-3 text-sm text-ink">{suggestion?.title}</p>
      <Field
        label="Why not?"
        hint="Meelu reads this before suggesting something similar again."
      >
        <Textarea
          rows={3}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </Field>
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
      <div className="mt-4 flex justify-end gap-2">
        <Button variant="ghost" onClick={close}>
          Cancel
        </Button>
        <Button variant="danger" disabled={busy} onClick={() => void reject()}>
          Reject
        </Button>
      </div>
    </Modal>
  );
}

function Pager({
  pagination,
  onPage,
}: {
  pagination: Pagination;
  onPage: (page: number) => void;
}) {
  const { page, page_size, total, total_pages, has_prev, has_next } =
    pagination;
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
