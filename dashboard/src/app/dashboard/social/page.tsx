"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ExternalLink } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { FilterChip, Page } from "@/components/page";
import { PlainButton, Section } from "@/components/view-tiles";
import { ConfirmDelete, Modal, Spinner } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { compact } from "@/lib/numbers";
import { formatRelative } from "@/lib/utils";
import { plainChips } from "@/features/prompt-chips/lib";
import { ComposioNote } from "@/features/connected-apps/composio-note";
import { DraftEditor, Drafts } from "./drafts";
import { ASK_ACTION, Mark, ORDER, PLATFORMS, activeOf } from "./platforms";
import type { Platform, SocialAccount, SocialDraft, SocialPost } from "./types";

const STARTERS = plainChips([
  "Which of my posts did best?",
  "Did my posts bring visitors to my site?",
  "Write a LinkedIn post about my latest page",
]);
const FRESH_MS = 15 * 60 * 1000;
const RECHECK_MS = 6000;
const PAGE_SIZE = 20;

function isStale(p: SocialPost): boolean {
  return !p.metricsRefreshedAt || Date.now() - new Date(p.metricsRefreshedAt).getTime() > FRESH_MS;
}

function useStaleRecheck(posts: SocialPost[] | undefined, refresh: () => Promise<void>, key: string) {
  const rechecked = useRef<string | null>(null);
  useEffect(() => {
    if (!posts?.some(isStale) || rechecked.current === key) return;
    rechecked.current = key;
    const timer = window.setTimeout(() => void refresh(), RECHECK_MS);
    return () => window.clearTimeout(timer);
  }, [posts, refresh, key]);
}

export default function SocialPage() {
  const accounts = useApi<SocialAccount[]>("/api/v1/social/accounts");
  const [size, setSize] = useState(PAGE_SIZE);
  const linkedin = usePagedApi<SocialPost>(`/api/v1/social/linkedin/posts?page=1&page_size=${size}`);
  const twitter = usePagedApi<SocialPost>(`/api/v1/social/twitter/posts?page=1&page_size=${size}`);
  const reddit = usePagedApi<SocialPost>(`/api/v1/social/reddit/posts?page=1&page_size=${size}`);
  const drafts = usePagedApi<SocialDraft>("/api/v1/social/drafts?state=draft&page=1&page_size=50");
  const [editing, setEditing] = useState<SocialDraft | null>(null);
  const refreshAccounts = accounts.refresh;
  const refreshDrafts = drafts.refresh;

  useEffect(() => {
    const onFocus = () => {
      void refreshAccounts();
      void refreshDrafts();
    };
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshAccounts, refreshDrafts]);

  useStaleRecheck(linkedin.data?.data, linkedin.refresh, `linkedin:${size}`);
  useStaleRecheck(twitter.data?.data, twitter.refresh, `twitter:${size}`);
  useStaleRecheck(reddit.data?.data, reddit.refresh, `reddit:${size}`);

  const connected = ORDER.filter((p) => activeOf(accounts.data, p).length > 0);
  const reload = () => {
    void linkedin.refresh();
    void twitter.refresh();
    void reddit.refresh();
    void drafts.refresh();
  };

  return (
    <PageEnter>
      <Page
        title="Social"
        subtitle="Write drafts for X, LinkedIn and Reddit, or let Meelu write them, and post each one when you are ready. A post goes out only after you confirm it."
        askAction={ASK_ACTION}
        askTitle="Ask Meelu — Social"
        askChips={STARTERS}
        askHint="Ask which posts brought visitors and which platform works better, or get help writing a post."
      >
        {accounts.error && !accounts.data ? (
          <p className="text-sm text-bad">{accounts.error}</p>
        ) : (
          <Accounts accounts={accounts.data} loading={accounts.loading && !accounts.data} onChanged={() => void refreshAccounts()} />
        )}

        <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
          <div className="flex flex-col gap-5">
            <DraftEditor
              key={editing?.id ?? "new"}
              editing={editing}
              onSaved={() => void drafts.refresh()}
              onCancelEdit={() => setEditing(null)}
            />
            <Drafts
              drafts={drafts.data?.data ?? []}
              loading={drafts.loading && !drafts.data}
              accounts={accounts.data}
              onEdit={(d) => {
                setEditing(d);
                window.scrollTo({ top: 0, behavior: "smooth" });
              }}
              onChanged={reload}
            />
          </div>
          {connected.length === 0 && accounts.data ? (
            <div className="rounded-2xl border border-dashed border-edge2 p-6 text-center text-sub">
              Connect X, LinkedIn or Reddit to post your drafts and see how each post does.
            </div>
          ) : (
            <Posts
              linkedin={linkedin.data?.data ?? []}
              twitter={twitter.data?.data ?? []}
              reddit={reddit.data?.data ?? []}
              loading={
                (linkedin.loading && !linkedin.data) || (twitter.loading && !twitter.data) || (reddit.loading && !reddit.data)
              }
              more={Boolean(
                linkedin.data?.pagination.has_next || twitter.data?.pagination.has_next || reddit.data?.pagination.has_next,
              )}
              onMore={() => setSize((n) => n + PAGE_SIZE)}
              onChanged={reload}
            />
          )}
        </div>
      </Page>
    </PageEnter>
  );
}

function Accounts({
  accounts,
  loading,
  onChanged,
}: {
  accounts: SocialAccount[] | null;
  loading: boolean;
  onChanged: () => void;
}) {
  const [busy, setBusy] = useState<Platform | null>(null);
  const [error, setError] = useState<string | null>(null);

  const connect = async (app: Platform) => {
    setBusy(app);
    setError(null);
    try {
      const link = await api<{ url: string }>("/api/v1/connected-apps", {
        method: "POST",
        body: { desk: "social", app },
      });
      window.open(link.url, "_blank", "noopener");
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the sign-in");
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <Spinner />;

  return (
    <div className="flex flex-col gap-2">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {ORDER.map((platform) => {
          const account = (accounts ?? []).find((a) => a.app === platform);
          const active = account?.connections.filter((c) => c.status === "ACTIVE") ?? [];
          const waiting = account?.connections.some((c) => c.status !== "ACTIVE") ?? false;
          return (
            <div key={platform} className="flex items-center gap-3 rounded-2xl border border-edge bg-panel p-4">
              <Mark platform={platform} />
              <div className="min-w-0 flex-1">
                <div className="font-semibold text-ink">{PLATFORMS[platform].label}</div>
                <div className="truncate text-[13px] text-sub">
                  {active.length
                    ? active.map((c) => c.label ?? "Connected account").join(", ")
                    : waiting
                      ? "Waiting for the sign-in to finish"
                      : PLATFORMS[platform].blurb}
                </div>
              </div>
              {active.length > 0 ? (
                <span className="rounded-full bg-[#ecfdf5] px-2.5 text-xs font-semibold leading-6 text-good">Connected</span>
              ) : (
                <PlainButton variant="primary" disabled={busy !== null} onClick={() => void connect(platform)}>
                  {busy === platform ? "Opening…" : `Connect ${PLATFORMS[platform].label}`}
                </PlainButton>
              )}
            </div>
          );
        })}
      </div>
      {error && <p className="text-sm text-bad">{error}</p>}
      <p className="text-xs text-faint">Meelu tracks only the posts you make here, and you can disconnect an account in Settings.</p>
      <ComposioNote />
    </div>
  );
}

type Filter = "all" | Platform;

interface Row {
  platform: Platform;
  post: SocialPost;
}

function Posts({
  linkedin,
  twitter,
  reddit,
  loading,
  more,
  onMore,
  onChanged,
}: {
  linkedin: SocialPost[];
  twitter: SocialPost[];
  reddit: SocialPost[];
  loading: boolean;
  more: boolean;
  onMore: () => void;
  onChanged: () => void;
}) {
  const [filter, setFilter] = useState<Filter>("all");
  const [open, setOpen] = useState<Row | null>(null);
  const rows = useMemo(() => {
    const all: Row[] = [
      ...linkedin.map((post) => ({ platform: "linkedin" as const, post })),
      ...twitter.map((post) => ({ platform: "twitter" as const, post })),
      ...reddit.map((post) => ({ platform: "reddit" as const, post })),
    ];
    return all
      .filter((r) => filter === "all" || r.platform === filter)
      .sort((a, b) => b.post.postedAt.localeCompare(a.post.postedAt));
  }, [linkedin, twitter, reddit, filter]);

  return (
    <Section
      title="Your posts"
      aside={
        <span role="group" aria-label="Filter posts" className="inline-flex gap-1.5">
          {(["all", ...ORDER] as Filter[]).map((f) => (
            <FilterChip key={f} active={filter === f} onClick={() => setFilter(f)}>
              {f === "all" ? "All" : PLATFORMS[f].label}
            </FilterChip>
          ))}
        </span>
      }
    >
      <p className="-mt-1 text-xs text-faint">The numbers update when you open this page, but no more than once every 15 minutes.</p>
      {loading ? (
        <Spinner />
      ) : rows.length === 0 ? (
        <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">
          No posts yet. The drafts you post from here will show up with their numbers.
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          {rows.map((r) => (
            <button
              key={`${r.platform}:${r.post.id}`}
              type="button"
              onClick={() => setOpen(r)}
              className="flex items-start gap-3 rounded-2xl border border-edge bg-panel p-4 text-left transition-colors hover:border-edge2 cursor-pointer"
            >
              <Mark platform={r.platform} size={30} />
              <div className="min-w-0 flex-1">
                {r.post.title && <div className="line-clamp-1 text-[14px] font-semibold text-ink">{r.post.title}</div>}
                <div className="line-clamp-2 text-[14px] text-ink">{r.post.text}</div>
                <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-faint">
                  <span>{formatRelative(r.post.postedAt)}</span>
                  {r.platform === "reddit" && r.post.subreddit && <span>r/{r.post.subreddit}</span>}
                  {r.platform === "reddit" && r.post.score != null && <span>{compact(r.post.score)} points</span>}
                  {r.platform === "reddit" && r.post.comments != null && <span>{compact(r.post.comments)} comments</span>}
                  {r.platform === "twitter" && r.post.impressions != null && <span>{compact(r.post.impressions)} views</span>}
                  {r.platform !== "reddit" && r.post.likes != null && (
                    <span>
                      {compact(r.post.likes)} {r.platform === "twitter" ? "likes" : "reactions"}
                    </span>
                  )}
                  {r.platform === "twitter" && r.post.comments != null && <span>{compact(r.post.comments)} replies</span>}
                  {r.platform === "twitter" && r.post.reposts != null && <span>{compact(r.post.reposts)} reposts</span>}
                  {r.post.metricsError ? (
                    <span className="text-warn">numbers could not update</span>
                  ) : !r.post.metricsRefreshedAt ? (
                    <span>updating…</span>
                  ) : null}
                </div>
              </div>
            </button>
          ))}
          {more && (
            <PlainButton className="w-fit" onClick={onMore}>
              Show more
            </PlainButton>
          )}
        </div>
      )}
      {open && (
        <PostDetail
          platform={open.platform}
          postId={open.post.id}
          onClose={() => {
            setOpen(null);
            onChanged();
          }}
        />
      )}
    </Section>
  );
}

function PostDetail({ platform, postId, onClose }: { platform: Platform; postId: string; onClose: () => void }) {
  const { data: post, error, refresh } = useApi<SocialPost>(`/api/v1/social/${platform}/posts/${postId}`);
  const [busy, setBusy] = useState(false);
  const [refreshError, setRefreshError] = useState<string | null>(null);
  const [removing, setRemoving] = useState(false);
  const rechecked = useRef(false);
  const label = PLATFORMS[platform].label;

  useEffect(() => {
    if (!post || rechecked.current || !isStale(post)) return;
    rechecked.current = true;
    const timer = window.setTimeout(() => void refresh(), RECHECK_MS);
    return () => window.clearTimeout(timer);
  }, [post, refresh]);

  const refreshNow = async () => {
    setBusy(true);
    setRefreshError(null);
    try {
      await api(`/api/v1/social/${platform}/posts/${postId}/refresh`, { method: "POST" });
      await refresh();
    } catch (e) {
      setRefreshError(e instanceof Error ? e.message : "Could not update the numbers");
    } finally {
      setBusy(false);
    }
  };

  const isX = platform === "twitter";
  const stats = !post
    ? []
    : platform === "reddit"
      ? [
          { label: "Points", value: post.score },
          { label: "Comments", value: post.comments },
        ]
      : isX
      ? [
          { label: "Views", value: post.impressions },
          { label: "Likes", value: post.likes },
          { label: "Replies", value: post.comments },
          { label: "Reposts", value: post.reposts },
          { label: "Quotes", value: post.quotes },
          { label: "Bookmarks", value: post.bookmarks },
        ]
      : [{ label: "Reactions", value: post.likes }];

  return (
    <Modal open onClose={onClose} title={`${label} post`}>
      {!post ? (
        error ? <p className="text-sm text-bad">{error}</p> : <Spinner />
      ) : (
        <div className="flex flex-col gap-4">
          {post.title && <p className="text-[15px] font-semibold text-ink">{post.title}</p>}
          <p className="whitespace-pre-wrap text-sm text-ink">{post.text}</p>
          <p className="text-xs text-sub">
            Posted {new Date(post.postedAt).toLocaleString()}
            {post.subreddit && ` in r/${post.subreddit}`}
            {post.accountLabel && ` by ${post.accountLabel}`}
            {post.visibility && ` · ${post.visibility === "PUBLIC" ? "anyone" : "connections only"}`}
          </p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {stats.map((s) => (
              <div key={s.label} className="rounded-xl border border-edge p-3">
                <div className="text-xs text-sub">{s.label}</div>
                <div className="mt-1 text-xl font-semibold tabular-nums text-ink">
                  {s.value == null ? "—" : s.value.toLocaleString()}
                </div>
              </div>
            ))}
          </div>
          <p className="text-xs text-faint">
            {post.metricsRefreshedAt ? `Numbers from ${formatRelative(post.metricsRefreshedAt)}.` : "Getting the numbers…"}
            {platform === "linkedin" && " For a personal post, LinkedIn shares only the reaction count."}
          </p>
          {post.metricsError && <p className="text-xs text-warn">Last update failed: {post.metricsError}</p>}
          {refreshError && <p className="text-xs text-bad">{refreshError}</p>}
          <div className="flex flex-wrap items-center justify-between gap-2">
            {post.url ? (
              <a
                href={post.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-sm font-semibold text-accent-hi"
              >
                Open on {label} <ExternalLink size={12} />
              </a>
            ) : (
              <span />
            )}
            <span className="flex gap-2">
              <PlainButton disabled={busy} onClick={() => void refreshNow()}>
                {busy ? "Updating…" : "Update numbers"}
              </PlainButton>
              <PlainButton variant="ghost" onClick={() => setRemoving(true)}>
                Stop tracking
              </PlainButton>
            </span>
          </div>
        </div>
      )}
      <ConfirmDelete
        open={removing}
        onClose={() => setRemoving(false)}
        what={`Meelu's record of this post (the post itself stays on ${label})`}
        onConfirm={async () => {
          await api(`/api/v1/social/${platform}/posts/${postId}`, { method: "DELETE" });
          setRemoving(false);
          onClose();
        }}
      />
    </Modal>
  );
}
