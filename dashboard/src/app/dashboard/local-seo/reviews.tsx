"use client";

import { useState } from "react";
import { Send, Sparkles, Star, Trash2 } from "lucide-react";
import { Badge, Button, Card, Select, Spinner, Textarea } from "@/components/ui";
import { api, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/local-seo";
import { useAgentTasks } from "../agent-tasks";
import { BASE, LOCAL_ASK, errorText } from "./lib";
import type { LocalLocation, LocalReview } from "./types";

const PAGE_SIZE = 20;
type Filter = "all" | "unanswered" | "drafts" | "low";

const FILTERS: Record<Filter, { label: string; query: string }> = {
  all: { label: "All reviews", query: "" },
  unanswered: { label: "Unanswered", query: "&replied=false" },
  drafts: { label: "Drafts to post", query: "&hasDraft=true" },
  low: { label: "1 star", query: "&rating=1" },
};

function Stars({ rating }: { rating?: number }) {
  return (
    <span className="inline-flex" aria-label={`${rating ?? 0} stars`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <Star key={n} size={13} className={n <= (rating ?? 0) ? "fill-current text-warn" : "text-edge2"} />
      ))}
    </span>
  );
}

export function ReviewsTab({ location }: { location: LocalLocation }) {
  const [filter, setFilter] = useState<Filter>("unanswered");
  const [page, setPage] = useState(1);
  const reviews = usePagedApi<LocalReview>(
    `${BASE}/reviews?locationId=${location.id}&page=${page}&page_size=${PAGE_SIZE}${FILTERS[filter].query}`,
  );
  const { launchTask } = useAgentTasks();
  const rows = reviews.data?.data ?? [];
  const pagination = reviews.data?.pagination;
  const draftPrompt = chips.audits().find((c) => c.label === "Draft replies to reviews");

  return (
    <section>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <Select
          className="w-48"
          aria-label="Show"
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value as Filter);
            setPage(1);
          }}
        >
          {(Object.keys(FILTERS) as Filter[]).map((f) => (
            <option key={f} value={f}>
              {FILTERS[f].label}
            </option>
          ))}
        </Select>
        {draftPrompt && (
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              launchTask({
                title: "Local SEO — Draft replies",
                endpoint: LOCAL_ASK,
                emptyHint: draftPrompt.blurb ?? draftPrompt.label,
                suggestions: chips.audits(),
                draft: {},
                autoStart: draftPrompt.prompt,
                onCreated: () => void reviews.refresh(),
              })
            }
          >
            <Sparkles size={13} /> Draft replies with Meelu
          </Button>
        )}
      </div>

      {reviews.loading && !reviews.data ? (
        <Spinner className="py-12" />
      ) : rows.length === 0 ? (
        <Card className="p-8 text-center text-sm text-sub">
          {filter === "unanswered" ? "Every review has a reply." : "No reviews here yet."}
        </Card>
      ) : (
        <div className="space-y-3">
          {rows.map((r) => (
            <ReviewCard key={r.id} review={r} onChanged={() => void reviews.refresh()} />
          ))}
        </div>
      )}

      {pagination && pagination.total_pages > 1 && (
        <div className="mt-4 flex items-center justify-between text-xs text-sub">
          <span>
            Page {pagination.page} of {pagination.total_pages}
          </span>
          <span className="flex gap-2">
            <Button variant="outline" size="sm" disabled={!pagination.has_prev} onClick={() => setPage((n) => n - 1)}>
              Previous
            </Button>
            <Button variant="outline" size="sm" disabled={!pagination.has_next} onClick={() => setPage((n) => n + 1)}>
              Next
            </Button>
          </span>
        </div>
      )}
    </section>
  );
}

function ReviewCard({ review, onChanged }: { review: LocalReview; onChanged: () => void }) {
  const [text, setText] = useState(review.replyDraft ?? "");
  const [editing, setEditing] = useState(!review.reply && Boolean(review.replyDraft));
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(work: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await work();
      onChanged();
    } catch (e) {
      setError(errorText(e, "Something went wrong"));
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  }

  const saveDraft = () =>
    run(() => api(`${BASE}/reviews/${review.id}`, { method: "PATCH", body: { replyDraft: text } }));
  const post = () =>
    run(async () => {
      await api(`${BASE}/reviews/${review.id}/reply`, { method: "PUT", body: { text: text.trim() } });
      setEditing(false);
    });
  const removeReply = () => run(() => api(`${BASE}/reviews/${review.id}/reply`, { method: "DELETE" }));

  return (
    <Card className="p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="flex items-center gap-2">
          <Stars rating={review.rating} />
          <span className="text-sm font-medium text-ink">{review.reviewer ?? "A Google user"}</span>
        </span>
        <span className="flex items-center gap-2 text-xs text-faint">
          {review.replyDraft && !review.reply && <Badge tone="accent">draft</Badge>}
          {!review.reply && !review.replyDraft && <Badge tone="warn">no reply</Badge>}
          {review.postedAt && formatRelative(review.postedAt)}
        </span>
      </div>
      <p className="mt-2 whitespace-pre-wrap text-sm text-ink">{review.text || <span className="text-faint">Rating only, no text.</span>}</p>

      {review.reply && !editing && (
        <div className="mt-3 rounded-md border-l-2 border-accent bg-panel2 px-3 py-2">
          <p className="text-xs text-sub">Your reply{review.repliedAt ? ` · ${formatRelative(review.repliedAt)}` : ""}</p>
          <p className="mt-1 whitespace-pre-wrap text-sm text-ink">{review.reply}</p>
          <span className="mt-2 flex gap-2">
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setText(review.reply ?? "");
                setEditing(true);
              }}
            >
              Edit reply
            </Button>
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => void removeReply()}>
              <Trash2 size={12} /> Remove reply
            </Button>
          </span>
        </div>
      )}

      {!review.reply && !editing && (
        <Button className="mt-3" size="sm" variant="outline" onClick={() => setEditing(true)}>
          Write a reply
        </Button>
      )}

      {editing && (
        <div className="mt-3">
          <Textarea
            rows={4}
            value={text}
            aria-label="Reply"
            onChange={(e) => {
              setText(e.target.value);
              setConfirming(false);
            }}
            placeholder="Thank them by name and answer what they said."
          />
          <div className="mt-2 flex flex-wrap items-center justify-end gap-2">
            {confirming ? (
              <>
                <span className="text-xs text-sub">Posts publicly on Google now, as the business.</span>
                <Button size="sm" variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
                  Cancel
                </Button>
                <Button size="sm" disabled={busy} onClick={() => void post()}>
                  {busy ? "Posting…" : "Post reply"}
                </Button>
              </>
            ) : (
              <>
                <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
                  Close
                </Button>
                {!review.reply && (
                  <Button size="sm" variant="outline" disabled={busy} onClick={() => void saveDraft()}>
                    Save draft
                  </Button>
                )}
                <Button size="sm" disabled={!text.trim() || busy} onClick={() => setConfirming(true)}>
                  <Send size={12} /> {review.reply ? "Update reply" : "Post reply"}
                </Button>
              </>
            )}
          </div>
        </div>
      )}
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
    </Card>
  );
}
