"use client";

import { useState } from "react";
import { Copy, Star, X } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, type BadgeTone, Button, Card, Input, Select, Spinner, Textarea } from "@/components/ui";
import { api, usePagedApi } from "@/lib/use-api";
import type { LocalReview, LocalSentiment } from "@/lib/types";
import { cn, formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/local";
import { useLocalDesk, useRefreshOnSync } from "../local-context";
import { LocalTaskCards, Pager } from "../widgets";

const PAGE_SIZE = 10;

type Filter = "all" | "unanswered" | "low";

const FILTERS: Array<{ key: Filter; label: string; query: string }> = [
  { key: "all", label: "All", query: "" },
  { key: "unanswered", label: "Without a reply", query: "&unanswered=true" },
  { key: "low", label: "Rating 2 or less", query: "&maxRating=2" },
];

const SENTIMENT_TONE: Record<LocalSentiment, BadgeTone> = {
  positive: "good",
  neutral: "neutral",
  negative: "bad",
};

export default function LocalReviewsPage() {
  const { location } = useLocalDesk();
  const [filter, setFilter] = useState<Filter>("all");
  const [sentiment, setSentiment] = useState<LocalSentiment | "">("");
  const [topic, setTopic] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const query = [
    FILTERS.find((f) => f.key === filter)?.query ?? "",
    sentiment ? `&sentiment=${sentiment}` : "",
    topic ? `&topic=${encodeURIComponent(topic)}` : "",
    search.trim() ? `&search=${encodeURIComponent(search.trim())}` : "",
  ].join("");
  const reviews = usePagedApi<LocalReview>(
    location ? `/api/v1/local/locations/${location.id}/reviews?page=${page}&page_size=${PAGE_SIZE}${query}` : null,
  );
  useRefreshOnSync(reviews.refresh);

  const reset = <T,>(set: (v: T) => void) => (v: T) => {
    set(v);
    setPage(1);
  };

  const rows = reviews.data?.data ?? [];
  const pagination = reviews.data?.pagination;

  return (
    <PageEnter>
      <Card className="p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-4">
          <div>
            <h2 className="font-display text-lg text-ink">Reviews</h2>
            <p className="text-xs text-faint">Post the reply in Google. Meelu never posts.</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <label className="sr-only" htmlFor="review-search">
              Search reviews
            </label>
            <Input
              id="review-search"
              type="search"
              className="w-48"
              placeholder="Search the text"
              value={search}
              onChange={(e) => reset(setSearch)(e.target.value)}
            />
            <label className="sr-only" htmlFor="review-sentiment">
              Sentiment
            </label>
            <Select
              id="review-sentiment"
              className="w-36"
              value={sentiment}
              onChange={(e) => reset(setSentiment)(e.target.value as LocalSentiment | "")}
            >
              <option value="">Any sentiment</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </Select>
            {FILTERS.map((f) => (
              <button
                key={f.key}
                type="button"
                onClick={() => reset(setFilter)(f.key)}
                className={cn(
                  "cursor-pointer rounded-full border px-3 py-1.5 text-xs transition-colors",
                  filter === f.key
                    ? "border-accent bg-accent text-white"
                    : "border-edge bg-panel text-ink hover:bg-panel2",
                )}
              >
                {f.label}
              </button>
            ))}
            {topic && (
              <button
                type="button"
                onClick={() => reset(setTopic)(null)}
                className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-accent/30 bg-accent-soft px-3 py-1.5 text-xs text-accent"
              >
                Topic: {topic} <X size={12} />
              </button>
            )}
          </div>
        </div>

        {reviews.loading && !reviews.data ? (
          <Spinner className="py-8" />
        ) : reviews.error ? (
          <p className="px-4 py-5 text-sm text-bad">{reviews.error}</p>
        ) : rows.length === 0 ? (
          <p className="px-4 py-5 text-sm text-sub">No reviews match.</p>
        ) : (
          <ul>
            {rows.map((r) => (
              <ReviewItem
                key={`${r.id}:${r.replyDraft ?? ""}`}
                review={r}
                onTopic={reset(setTopic)}
                onSaved={() => void reviews.refresh()}
              />
            ))}
          </ul>
        )}
        {pagination && (
          <Pager page={pagination.page} pageSize={pagination.page_size} total={pagination.total} onPage={setPage} />
        )}
      </Card>
      <LocalTaskCards title="Ask Meelu" chips={chips.reviews()} onRan={() => void reviews.refresh()} />
    </PageEnter>
  );
}

function Stars({ rating }: { rating?: number | null }) {
  if (!rating) return <span className="text-xs text-faint">No rating</span>;
  return (
    <span className="inline-flex items-center gap-0.5" aria-label={`${rating} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <Star
          key={n}
          size={13}
          className={n <= rating ? "fill-warn text-warn" : "text-edge2"}
          aria-hidden
        />
      ))}
    </span>
  );
}

function ReviewItem({
  review,
  onTopic,
  onSaved,
}: {
  review: LocalReview;
  onTopic: (topic: string) => void;
  onSaved: () => void;
}) {
  const [draft, setDraft] = useState(review.replyDraft ?? "");
  const [saving, setSaving] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const changed = draft.trim() !== (review.replyDraft ?? "").trim();

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      await api(`/api/v1/local/reviews/${review.id}`, { method: "PATCH", body: { replyDraft: draft } });
      onSaved();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The draft did not save.");
    } finally {
      setSaving(false);
    }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(draft);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("Copying failed. Select the text and copy it.");
    }
  };

  return (
    <li className="border-b border-edge px-4 py-4 last:border-0">
      <div className="flex flex-wrap items-center gap-2">
        <Stars rating={review.rating} />
        <span className="text-sm font-medium text-ink">{review.reviewer ?? "A Google user"}</span>
        <span className="text-xs text-faint">{formatRelative(review.postedAt)}</span>
        {review.sentiment && <Badge tone={SENTIMENT_TONE[review.sentiment]}>{review.sentiment}</Badge>}
        {review.topics.map((t) => (
          <button key={t} type="button" onClick={() => onTopic(t)} className="cursor-pointer" title={`Show reviews about ${t}`}>
            <Badge>{t}</Badge>
          </button>
        ))}
      </div>
      {review.text ? (
        <p className="mt-2 whitespace-pre-line text-sm text-ink">{review.text}</p>
      ) : (
        <p className="mt-2 text-sm text-faint">A rating with no text.</p>
      )}

      {review.reply ? (
        <div className="mt-3 rounded-xl border border-edge bg-panel2 px-3 py-2.5">
          <p className="text-xs font-medium text-sub">
            Your reply{review.repliedAt ? ` · ${formatRelative(review.repliedAt)}` : ""}
          </p>
          <p className="mt-1 whitespace-pre-line text-sm text-ink">{review.reply}</p>
        </div>
      ) : (
        <div className="mt-3">
          <label className="mb-1.5 block text-xs font-medium text-sub" htmlFor={`draft-${review.id}`}>
            Reply draft
          </label>
          <Textarea
            id={`draft-${review.id}`}
            rows={3}
            value={draft}
            placeholder="Write a reply, or ask Meelu to draft one."
            onChange={(e) => setDraft(e.target.value)}
          />
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs text-faint">Post the reply in Google. Meelu never posts.</span>
            <span className="flex items-center gap-2">
              <Button size="sm" variant="ghost" disabled={!draft.trim()} onClick={() => void copy()}>
                <Copy size={12} /> {copied ? "Copied" : "Copy"}
              </Button>
              <Button size="sm" disabled={!changed || saving} onClick={() => void save()}>
                {saving ? "Saving…" : "Save draft"}
              </Button>
            </span>
          </div>
          {error && <p className="mt-1 text-xs text-bad">{error}</p>}
        </div>
      )}
    </li>
  );
}
