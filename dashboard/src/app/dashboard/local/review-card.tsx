"use client";

import { useState } from "react";
import { Chip } from "@/components/page";
import { PlainButton } from "@/components/view-tiles";
import { api } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import { BASE, errorText } from "./lib";
import type { LocalReview } from "./types";

function Stars({ rating }: { rating?: number }) {
  const n = rating ?? 0;
  return (
    <span className="text-[13px] tracking-wide text-warn" aria-label={`${n} stars`}>
      {"★".repeat(n)}
      <span className="text-edge2">{"★".repeat(Math.max(0, 5 - n))}</span>
    </span>
  );
}

export function ReviewCard({
  review,
  onChanged,
  onSkip,
}: {
  review: LocalReview;
  onChanged: () => void;
  onSkip?: () => void;
}) {
  const [text, setText] = useState(review.replyDraft ?? review.reply ?? "");
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (work: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await work();
      setEditing(false);
      onChanged();
    } catch (e) {
      setError(errorText(e, "Something went wrong"));
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  };

  const saveDraft = () =>
    run(() => api(`${BASE}/reviews/${review.id}`, { method: "PATCH", body: { replyDraft: text.trim() } }));
  const post = () =>
    run(() => api(`${BASE}/reviews/${review.id}/reply`, { method: "PUT", body: { text: text.trim() } }));
  const removeReply = () => run(() => api(`${BASE}/reviews/${review.id}/reply`, { method: "DELETE" }));

  const draft = !review.reply && review.replyDraft;

  return (
    <div className="flex flex-col gap-2 rounded-2xl border border-edge bg-panel p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="flex items-center gap-2">
          <span className="font-semibold text-ink">{review.reviewer ?? "A Google user"}</span>
          <Stars rating={review.rating} />
        </span>
        <span className="text-xs text-faint">{review.postedAt ? formatRelative(review.postedAt) : ""}</span>
      </div>
      <p className="whitespace-pre-wrap text-[14px] text-ink">
        {review.text || <span className="text-faint">Rating only, no text.</span>}
      </p>

      {review.reply && !editing && (
        <div className="rounded-xl border-l-2 border-good bg-[#ecfdf5] px-3 py-2">
          <div className="text-xs font-semibold text-good">
            Your reply{review.repliedAt ? ` · ${formatRelative(review.repliedAt)}` : ""}
          </div>
          <p className="mt-1 whitespace-pre-wrap text-[13.5px] text-ink">{review.reply}</p>
          <div className="mt-1.5 flex gap-2">
            <PlainButton
              variant="ghost"
              onClick={() => {
                setText(review.reply ?? "");
                setEditing(true);
              }}
            >
              Edit reply
            </PlainButton>
            <PlainButton variant="ghost" disabled={busy} onClick={() => void removeReply()}>
              Remove reply
            </PlainButton>
          </div>
        </div>
      )}

      {draft && !editing && (
        <div className="rounded-xl bg-accent-soft px-3 py-2">
          <div className="text-xs font-semibold text-accent-hi">Meelu&apos;s draft reply</div>
          <p className="mt-1 whitespace-pre-wrap text-[13.5px] text-ink">{review.replyDraft}</p>
        </div>
      )}

      {editing && (
        <div>
          <label className="sr-only" htmlFor={`reply-${review.id}`}>
            Reply
          </label>
          <textarea
            id={`reply-${review.id}`}
            rows={4}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setConfirming(false);
            }}
            placeholder="Thank them by name and answer what they said."
            className="w-full rounded-[10px] border border-edge2 bg-panel p-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
          />
        </div>
      )}

      {!review.reply || editing ? (
        confirming ? (
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[#fcd34d] bg-[#fffbeb] px-3 py-2">
            <span className="mr-auto text-[13px] text-ink">Your business will post this on Google now, where everyone can see it.</span>
            <PlainButton variant="primary" disabled={busy} onClick={() => void post()}>
              {busy ? "Posting…" : "Post it"}
            </PlainButton>
            <PlainButton variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
              Cancel
            </PlainButton>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {(editing || draft) && (
              <PlainButton variant="primary" disabled={!text.trim() || busy} onClick={() => setConfirming(true)}>
                {review.reply ? "Update reply" : "Approve and post"}
              </PlainButton>
            )}
            {editing ? (
              <>
                {!review.reply && (
                  <PlainButton disabled={busy || !text.trim()} onClick={() => void saveDraft()}>
                    Save draft
                  </PlainButton>
                )}
                <PlainButton variant="ghost" onClick={() => setEditing(false)}>
                  Close
                </PlainButton>
              </>
            ) : (
              <PlainButton onClick={() => setEditing(true)}>{draft ? "Edit" : "Write a reply"}</PlainButton>
            )}
            {onSkip && !editing && (
              <PlainButton variant="ghost" onClick={onSkip}>
                Skip
              </PlainButton>
            )}
          </div>
        )
      ) : null}
      {!review.reply && !draft && !editing && <Chip className="w-fit bg-[#fffbeb] text-warn">No reply yet</Chip>}
      {error && <p className="text-sm text-bad">{error}</p>}
    </div>
  );
}
