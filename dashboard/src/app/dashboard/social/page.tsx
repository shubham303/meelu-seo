"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ExternalLink } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { FilterChip, Page, useAskMeelu } from "@/components/page";
import { PlainButton, Section } from "@/components/view-tiles";
import { ConfirmDelete, Modal, Spinner } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { compact } from "@/lib/numbers";
import { cn, formatRelative } from "@/lib/utils";
import { plainChips } from "@/features/prompt-chips/lib";
import type { Platform, SocialAccount, SocialPost } from "./types";

const ASK_ACTION = "ask-social";
const STARTERS = plainChips([
  "Which of my posts did best?",
  "Did my posts bring visitors to my site?",
  "Write a LinkedIn post about my latest page",
]);
const FRESH_MS = 15 * 60 * 1000;
const RECHECK_MS = 6000;
const PAGE_SIZE = 20;

const PLATFORMS: Record<Platform, { label: string; mark: string; bg: string; limit: number; blurb: string }> = {
  linkedin: { label: "LinkedIn", mark: "in", bg: "#0a66c2", limit: 3000, blurb: "Post as yourself" },
  twitter: { label: "X", mark: "X", bg: "#0f172a", limit: 280, blurb: "Post from your X account" },
};
const ORDER: Platform[] = ["linkedin", "twitter"];

function isStale(p: SocialPost): boolean {
  return !p.metricsRefreshedAt || Date.now() - new Date(p.metricsRefreshedAt).getTime() > FRESH_MS;
}

function activeOf(accounts: SocialAccount[] | null, platform: Platform) {
  return (accounts ?? []).find((a) => a.app === platform)?.connections.filter((c) => c.status === "ACTIVE") ?? [];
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
  const refreshAccounts = accounts.refresh;

  useEffect(() => {
    const onFocus = () => void refreshAccounts();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshAccounts]);

  useStaleRecheck(linkedin.data?.data, linkedin.refresh, `linkedin:${size}`);
  useStaleRecheck(twitter.data?.data, twitter.refresh, `twitter:${size}`);

  const connected = ORDER.filter((p) => activeOf(accounts.data, p).length > 0);
  const reload = () => {
    void linkedin.refresh();
    void twitter.refresh();
  };

  return (
    <PageEnter>
      <Page
        title="Social"
        subtitle="See your X and LinkedIn posts in one place and write new ones with Meelu. A post goes out only after you approve it."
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

        {accounts.data && connected.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-edge2 p-6 text-center text-sub">
            Connect X or LinkedIn to see your posts here and write new ones with Meelu.
          </div>
        ) : connected.length > 0 ? (
          <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
            <Composer accounts={accounts.data} platforms={connected} onPublished={reload} />
            <Posts
              linkedin={linkedin.data?.data ?? []}
              twitter={twitter.data?.data ?? []}
              loading={(linkedin.loading && !linkedin.data) || (twitter.loading && !twitter.data)}
              more={Boolean(linkedin.data?.pagination.has_next || twitter.data?.pagination.has_next)}
              onMore={() => setSize((n) => n + PAGE_SIZE)}
              onChanged={reload}
            />
          </div>
        ) : null}
      </Page>
    </PageEnter>
  );
}

function Mark({ platform, size = 36 }: { platform: Platform; size?: number }) {
  const p = PLATFORMS[platform];
  return (
    <div
      className="flex shrink-0 items-center justify-center rounded-[10px] font-bold text-white"
      style={{ background: p.bg, width: size, height: size, fontSize: Math.round(size * 0.4) }}
      aria-hidden
    >
      {p.mark}
    </div>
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
      <div className="grid gap-3 sm:grid-cols-2">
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
    </div>
  );
}

function Composer({
  accounts,
  platforms,
  onPublished,
}: {
  accounts: SocialAccount[] | null;
  platforms: Platform[];
  onPublished: () => void;
}) {
  const ask = useAskMeelu();
  const [picked, setPicked] = useState<Platform | null>(null);
  const platform = picked && platforms.includes(picked) ? picked : platforms[0];
  const [text, setText] = useState("");
  const [connectionId, setConnectionId] = useState("");
  const [visibility, setVisibility] = useState<"PUBLIC" | "CONNECTIONS">("PUBLIC");
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<SocialPost | null>(null);

  const connections = activeOf(accounts, platform);
  const chosen = connections.length > 1 ? connectionId || null : null;
  const limit = PLATFORMS[platform].limit;
  const length = [...text.trim()].length;
  const ready =
    length > 0 &&
    (platform === "twitter" || length <= limit) &&
    connections.length > 0 &&
    (connections.length === 1 || chosen !== null);
  const label = PLATFORMS[platform].label;

  const publish = async () => {
    setBusy(true);
    setError(null);
    try {
      const post = await api<SocialPost>(`/api/v1/social/${platform}/posts`, {
        method: "POST",
        body: { text: text.trim(), connectionId: chosen, ...(platform === "linkedin" ? { visibility } : {}) },
      });
      setDone(post);
      setText("");
      onPublished();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not post");
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  };

  const writeWithMeelu = () =>
    ask({
      askAction: ASK_ACTION,
      askTitle: `Write a ${label} post`,
      askHint: "Tell Meelu what the post is about, and it writes the post in your voice for you to publish.",
      autoStart: [
        `Help me write a ${label} post (at most ${limit} characters).`,
        text.trim() ? `Start from my draft:\n"""${text.trim()}"""` : "Ask me what it should be about if it is not clear from my site.",
        "Show me the text. Do not publish it; I will post it myself from the Social page.",
      ].join("\n"),
    });

  return (
    <section className="flex flex-col gap-3 rounded-2xl border border-edge bg-panel p-5">
      <h2 className="font-display text-lg font-bold text-ink">Write a post</h2>
      <div role="group" aria-label="Post to" className="flex flex-wrap gap-2">
        {platforms.map((p) => (
          <FilterChip
            key={p}
            active={p === platform}
            onClick={() => {
              setPicked(p);
              setConnectionId("");
              setConfirming(false);
              setDone(null);
            }}
          >
            {PLATFORMS[p].label}
          </FilterChip>
        ))}
      </div>
      <label className="sr-only" htmlFor="post-text">
        Post text
      </label>
      <textarea
        id="post-text"
        rows={7}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setConfirming(false);
          setDone(null);
        }}
        placeholder={`What do you want to say on ${label}? Use plain text, and links are fine.`}
        className="w-full rounded-[10px] border border-edge2 bg-panel p-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
      />
      <div className="flex flex-wrap items-center gap-2">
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
        {platform === "linkedin" && (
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
        <span className={cn("text-xs tabular-nums", length > limit ? "text-bad" : "text-faint")}>
          {length} / {limit}
          {platform === "twitter" && length > limit && ". Only X Premium accounts can post something this long."}
        </span>
        <span className="ml-auto flex flex-wrap gap-2">
          <PlainButton onClick={writeWithMeelu}>Write it with Meelu</PlainButton>
          <PlainButton variant="primary" disabled={!ready || busy} onClick={() => setConfirming(true)}>
            Post to {label}
          </PlainButton>
        </span>
      </div>
      {confirming && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[#fcd34d] bg-[#fffbeb] px-3 py-2.5">
          <div className="mr-auto">
            <div className="text-[14px] font-semibold text-ink">Post this to {label} now?</div>
            <div className="text-[13px] text-sub">It goes out from your account exactly as written.</div>
          </div>
          <PlainButton variant="primary" disabled={busy} onClick={() => void publish()}>
            {busy ? "Posting…" : "Post it"}
          </PlainButton>
          <PlainButton variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
            Cancel
          </PlainButton>
        </div>
      )}
      {error && <p className="text-sm text-bad">{error}</p>}
      {done && (
        <p className="text-[13px] text-good">
          Posted to {label}. Likes and comments show below in 15 minutes or less.{" "}
          {done.url && (
            <a href={done.url} target="_blank" rel="noreferrer" className="font-semibold text-accent-hi">
              Open the post
            </a>
          )}
        </p>
      )}
    </section>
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
  loading,
  more,
  onMore,
  onChanged,
}: {
  linkedin: SocialPost[];
  twitter: SocialPost[];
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
    ];
    return all
      .filter((r) => filter === "all" || r.platform === filter)
      .sort((a, b) => b.post.postedAt.localeCompare(a.post.postedAt));
  }, [linkedin, twitter, filter]);

  return (
    <Section
      title="Your posts"
      aside={
        <span role="group" aria-label="Filter posts" className="inline-flex gap-1.5">
          {(["all", "linkedin", "twitter"] as Filter[]).map((f) => (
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
          No posts yet. The posts you make from Meelu will show here with their numbers.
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
                <div className="line-clamp-2 text-[14px] text-ink">{r.post.text}</div>
                <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-faint">
                  <span>{formatRelative(r.post.postedAt)}</span>
                  {r.platform === "twitter" && r.post.impressions != null && <span>{compact(r.post.impressions)} views</span>}
                  {r.post.likes != null && (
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
          <p className="whitespace-pre-wrap text-sm text-ink">{post.text}</p>
          <p className="text-xs text-sub">
            Posted {new Date(post.postedAt).toLocaleString()}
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
            {!isX && " For a personal post, LinkedIn shares only the reaction count."}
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
