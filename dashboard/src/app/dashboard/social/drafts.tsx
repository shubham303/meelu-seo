"use client";

import { useState } from "react";
import { ExternalLink } from "lucide-react";
import { FilterChip, useAskMeelu } from "@/components/page";
import { PlainButton, Section } from "@/components/view-tiles";
import { Modal, Spinner } from "@/components/ui";
import { usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";
import { api } from "@/lib/use-api";
import { cn, formatRelative } from "@/lib/utils";
import {
  ASK_ACTION,
  Mark,
  ORDER,
  PLATFORMS,
  REDDIT_TITLE_LIMIT,
  activeOf,
  cleanSubreddit,
} from "./platforms";
import type { Platform, SocialAccount, SocialDraft } from "./types";

const INPUT =
  "w-full rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none";

function useSocialGuard() {
  const { hasDesk } = usePlan();
  return (work: () => void) => {
    if (!hasDesk("social")) {
      showPaywall();
      return;
    }
    work();
  };
}

export function DraftEditor({
  editing,
  onSaved,
  onCancelEdit,
}: {
  editing: SocialDraft | null;
  onSaved: () => void;
  onCancelEdit: () => void;
}) {
  const ask = useAskMeelu();
  const guard = useSocialGuard();
  const [network, setNetwork] = useState<Platform>(editing?.network ?? "linkedin");
  const [text, setText] = useState(editing?.text ?? "");
  const [subreddit, setSubreddit] = useState(editing?.subreddit ?? "");
  const [title, setTitle] = useState(editing?.title ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const label = PLATFORMS[network].label;
  const limit = PLATFORMS[network].limit;
  const length = [...text.trim()].length;
  const reddit = network === "reddit";
  const ready = length > 0 && (!reddit || (cleanSubreddit(subreddit) && title.trim()));

  const reset = () => {
    setText("");
    setSubreddit("");
    setTitle("");
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    setSaved(false);
    const body = {
      network,
      text: text.trim(),
      subreddit: reddit ? cleanSubreddit(subreddit) : null,
      title: reddit ? title.trim() : null,
    };
    try {
      if (editing) {
        await api(`/api/v1/social/drafts/${editing.id}`, { method: "PATCH", body });
        onCancelEdit();
      } else {
        await api("/api/v1/social/drafts", { method: "POST", body });
        reset();
        setSaved(true);
      }
      onSaved();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save the draft");
    } finally {
      setBusy(false);
    }
  };

  const writeWithMeelu = () =>
    ask({
      askAction: ASK_ACTION,
      askTitle: `Write a ${label} post`,
      askHint: "Tell Meelu what the post is about. It writes the post in your voice and saves it as a draft here.",
      autoStart: [
        `Help me write a ${label} post (at most ${limit} characters).`,
        reddit && cleanSubreddit(subreddit) ? `It goes in r/${cleanSubreddit(subreddit)}. Read the subreddit's rules first.` : "",
        reddit ? "A Reddit post needs a subreddit and a title. Ask me for the subreddit if I have not said it." : "",
        text.trim()
          ? `Start from my draft:\n"""${text.trim()}"""`
          : "Ask me what it should be about if it is not clear from my site.",
        "Save it as a draft on the Social page. Do not publish it; I will post it myself from there.",
      ]
        .filter(Boolean)
        .join("\n"),
    });

  return (
    <section className="flex flex-col gap-3 rounded-2xl border border-edge bg-panel p-5">
      <h2 className="font-display text-lg font-bold text-ink">{editing ? "Edit the draft" : "Write a draft"}</h2>
      <div role="group" aria-label="Post to" className="flex flex-wrap gap-2">
        {ORDER.map((p) => (
          <FilterChip
            key={p}
            active={p === network}
            onClick={() => {
              setNetwork(p);
              setSaved(false);
            }}
          >
            {PLATFORMS[p].label}
          </FilterChip>
        ))}
      </div>
      {reddit && (
        <div className="grid gap-2 sm:grid-cols-[minmax(0,180px)_minmax(0,1fr)]">
          <label className="flex flex-col gap-1 text-xs font-semibold text-sub">
            Subreddit
            <input
              value={subreddit}
              onChange={(e) => setSubreddit(e.target.value)}
              placeholder="r/smallbusiness"
              className={cn(INPUT, "h-9")}
            />
          </label>
          <label className="flex flex-col gap-1 text-xs font-semibold text-sub">
            Title
            <input
              value={title}
              maxLength={REDDIT_TITLE_LIMIT}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="What the post is about"
              className={cn(INPUT, "h-9")}
            />
          </label>
        </div>
      )}
      <label className="sr-only" htmlFor="draft-text">
        Post text
      </label>
      <textarea
        id="draft-text"
        rows={7}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setSaved(false);
        }}
        placeholder={`What do you want to say on ${label}? Use plain text, and links are fine.`}
        className={cn(INPUT, "p-3")}
      />
      <div className="flex flex-wrap items-center gap-2">
        <span className={cn("text-xs tabular-nums", length > limit ? "text-bad" : "text-faint")}>
          {length} / {limit}
          {network === "twitter" && length > limit && ". Only X Premium accounts can post something this long."}
        </span>
        <span className="ml-auto flex flex-wrap gap-2">
          {editing ? (
            <PlainButton variant="ghost" onClick={onCancelEdit}>
              Cancel
            </PlainButton>
          ) : (
            <PlainButton onClick={() => guard(writeWithMeelu)}>Write it with Meelu</PlainButton>
          )}
          <PlainButton variant="primary" disabled={!ready || busy} onClick={() => guard(() => void save())}>
            {busy ? "Saving…" : editing ? "Save changes" : "Save draft"}
          </PlainButton>
        </span>
      </div>
      {error && <p className="text-sm text-bad">{error}</p>}
      {saved && <p className="text-[13px] text-good">Saved. Your draft is in the list below, ready to post.</p>}
    </section>
  );
}

export function Drafts({
  drafts,
  loading,
  accounts,
  onEdit,
  onChanged,
}: {
  drafts: SocialDraft[];
  loading: boolean;
  accounts: SocialAccount[] | null;
  onEdit: (draft: SocialDraft) => void;
  onChanged: () => void;
}) {
  const guard = useSocialGuard();
  const [posting, setPosting] = useState<SocialDraft | null>(null);
  const [error, setError] = useState<string | null>(null);

  const discard = async (draft: SocialDraft) => {
    setError(null);
    try {
      await api(`/api/v1/social/drafts/${draft.id}`, { method: "PATCH", body: { state: "discarded" } });
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not discard the draft");
    }
  };

  return (
    <Section title="Drafts">
      <p className="-mt-1 text-xs text-faint">
        Drafts you write and drafts Meelu suggests wait here. Nothing goes out until you press Post and confirm.
      </p>
      {error && <p className="text-sm text-bad">{error}</p>}
      {loading ? (
        <Spinner />
      ) : drafts.length === 0 ? (
        <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">
          No drafts yet. Write one above, or ask Meelu to write one for you.
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          {drafts.map((d) => (
            <article key={d.id} className="flex items-start gap-3 rounded-2xl border border-edge bg-panel p-4">
              <Mark platform={d.network} size={30} />
              <div className="flex min-w-0 flex-1 flex-col gap-1.5">
                <div className="flex flex-wrap items-center gap-2 text-xs text-faint">
                  <span className="font-semibold text-sub">{PLATFORMS[d.network].label}</span>
                  {d.network === "reddit" && d.subreddit && <span>r/{d.subreddit}</span>}
                  <span>{d.createdBy === "user" ? "Written by you" : "Suggested by Meelu"}</span>
                  <span>{formatRelative(d.updatedAt)}</span>
                </div>
                {d.title && <div className="text-[14px] font-semibold text-ink">{d.title}</div>}
                <div className="line-clamp-4 whitespace-pre-wrap text-[14px] text-ink">{d.text}</div>
                {d.reason && <p className="text-[13px] text-sub">{d.reason}</p>}
                <div className="mt-1 flex flex-wrap gap-2">
                  <PlainButton variant="primary" onClick={() => guard(() => setPosting(d))}>
                    Post
                  </PlainButton>
                  <PlainButton onClick={() => onEdit(d)}>Edit</PlainButton>
                  <PlainButton variant="ghost" onClick={() => void discard(d)}>
                    Discard
                  </PlainButton>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
      {posting && (
        <PostDraftDialog
          draft={posting}
          accounts={accounts}
          onClose={() => setPosting(null)}
          onPosted={onChanged}
        />
      )}
    </Section>
  );
}

function PostDraftDialog({
  draft,
  accounts,
  onClose,
  onPosted,
}: {
  draft: SocialDraft;
  accounts: SocialAccount[] | null;
  onClose: () => void;
  onPosted: () => void;
}) {
  const [connectionId, setConnectionId] = useState("");
  const [visibility, setVisibility] = useState<"PUBLIC" | "CONNECTIONS">("PUBLIC");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<SocialDraft | null>(null);

  const label = PLATFORMS[draft.network].label;
  const connections = activeOf(accounts, draft.network);
  const chosen = connections.length > 1 ? connectionId || null : null;
  const where = draft.network === "reddit" ? `r/${draft.subreddit ?? "?"} on Reddit` : label;
  const missingReddit = draft.network === "reddit" && (!draft.subreddit || !draft.title);
  const ready = connections.length > 0 && (connections.length === 1 || chosen !== null) && !missingReddit;

  const post = async () => {
    setBusy(true);
    setError(null);
    try {
      const posted = await api<SocialDraft>(`/api/v1/social/drafts/${draft.id}/post`, {
        method: "POST",
        body: { connectionId: chosen, ...(draft.network === "linkedin" ? { visibility } : {}) },
      });
      setDone(posted);
      onPosted();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not post");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open onClose={onClose} title={done ? "Posted" : `Post to ${where}?`}>
      {done ? (
        <div className="flex flex-col gap-3">
          <p className="text-sm text-good">
            Posted to {where}. Its numbers show under Your posts in 15 minutes or less.
          </p>
          <div className="flex flex-wrap gap-2">
            {done.postUrl && (
              <a
                href={done.postUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-sm font-semibold text-accent-hi"
              >
                Open the post <ExternalLink size={12} />
              </a>
            )}
            <PlainButton className="ml-auto" onClick={onClose}>
              Close
            </PlainButton>
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          <p className="text-[13px] text-sub">This goes out publicly from your account, exactly as shown here.</p>
          <div className="flex flex-col gap-1.5 rounded-xl border border-edge bg-panel2 p-3">
            {draft.title && <div className="text-[14px] font-semibold text-ink">{draft.title}</div>}
            <p className="whitespace-pre-wrap text-sm text-ink">{draft.text}</p>
          </div>
          {connections.length === 0 ? (
            <p className="text-sm text-warn">Connect {label} at the top of this page first, then post the draft.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {connections.length > 1 && (
                <select
                  aria-label="Account"
                  value={connectionId}
                  onChange={(e) => setConnectionId(e.target.value)}
                  className="h-9 rounded-[10px] border border-edge2 bg-panel px-2 text-[13px] text-ink"
                >
                  <option value="">Pick an account</option>
                  {connections.map((c) => (
                    <option key={c.connectionId} value={c.connectionId}>
                      {c.label ?? c.connectionId}
                    </option>
                  ))}
                </select>
              )}
              {draft.network === "linkedin" && (
                <select
                  aria-label="Who can see it"
                  value={visibility}
                  onChange={(e) => setVisibility(e.target.value as "PUBLIC" | "CONNECTIONS")}
                  className="h-9 rounded-[10px] border border-edge2 bg-panel px-2 text-[13px] text-ink"
                >
                  <option value="PUBLIC">Anyone</option>
                  <option value="CONNECTIONS">Connections only</option>
                </select>
              )}
            </div>
          )}
          {missingReddit && (
            <p className="text-sm text-warn">A Reddit post needs a subreddit and a title. Edit the draft to add them.</p>
          )}
          {error && <p className="text-sm text-bad">{error}</p>}
          <div className="flex flex-wrap justify-end gap-2">
            <PlainButton variant="ghost" disabled={busy} onClick={onClose}>
              Cancel
            </PlainButton>
            <PlainButton variant="primary" disabled={!ready || busy} onClick={() => void post()}>
              {busy ? "Posting…" : `Post to ${label}`}
            </PlainButton>
          </div>
        </div>
      )}
    </Modal>
  );
}
