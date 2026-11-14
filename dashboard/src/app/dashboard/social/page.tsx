"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowRight, Cable, ExternalLink, RefreshCw, Send, Sparkles, Trash2 } from "lucide-react";
import { PageEnter } from "@/components/animate";
import {
  Badge,
  Button,
  Card,
  ConfirmDelete,
  Modal,
  PageHeader,
  Select,
  Spinner,
  Tabs,
  Textarea,
} from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/social";
import { AskButton } from "../ask-button";
import { useAgentTasks } from "../agent-tasks";
import type { Platform, SocialAccount, SocialPost } from "./types";

const SOCIAL_ASK = "/api/agent/ask-social";
const PAGE_SIZE = 25;
const FRESH_MS = 15 * 60 * 1000;
const RECHECK_MS = 6000;

const PLATFORMS: Record<Platform, { label: string; limit: number }> = {
  twitter: { label: "X", limit: 280 },
  linkedin: { label: "LinkedIn", limit: 3000 },
};

function isStale(p: SocialPost): boolean {
  return !p.metricsRefreshedAt || Date.now() - new Date(p.metricsRefreshedAt).getTime() > FRESH_MS;
}

function activeConnections(accounts: SocialAccount[] | null, platform: Platform) {
  return (accounts ?? [])
    .find((a) => a.app === platform)
    ?.connections.filter((c) => c.status === "ACTIVE") ?? [];
}

export default function SocialPage() {
  const accounts = useApi<SocialAccount[]>("/api/v1/social/accounts");
  const [platform, setPlatform] = useState<Platform>("twitter");
  const [page, setPage] = useState(1);
  const posts = usePagedApi<SocialPost>(`/api/v1/social/${platform}/posts?page=${page}&page_size=${PAGE_SIZE}`);
  const refreshAccounts = accounts.refresh;
  const refreshPosts = posts.refresh;

  useEffect(() => {
    const onFocus = () => void refreshAccounts();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshAccounts]);

  const rechecked = useRef<string | null>(null);
  const loaded = posts.data;
  useEffect(() => {
    const key = `${platform}:${page}`;
    if (!loaded?.data.some(isStale) || rechecked.current === key) return;
    rechecked.current = key;
    const timer = window.setTimeout(() => void refreshPosts(), RECHECK_MS);
    return () => window.clearTimeout(timer);
  }, [loaded, platform, page, refreshPosts]);

  return (
    <PageEnter>
      <PageHeader
        title="Social"
        description="Post on your own X and LinkedIn accounts from Meelu. Every post made here is tracked: its engagement (on LinkedIn, reactions only) and the visits it sends to your site."
        actions={
          <AskButton
            title="Ask — Social"
            endpoint={SOCIAL_ASK}
            hint="Ask which posts brought visitors, which platform works better, or for help drafting a post."
            suggestions={chips.insights()}
            onRan={() => void refreshPosts()}
          />
        }
      />

      <Accounts accounts={accounts.data} loading={accounts.loading && !accounts.data} onChanged={() => void refreshAccounts()} />

      <Composer
        accounts={accounts.data}
        onPublished={(p) => {
          setPlatform(p);
          setPage(1);
          void refreshPosts();
        }}
      />

      <InsightCards onRan={() => void refreshPosts()} />

      <Tabs
        active={platform}
        onChange={(k) => {
          setPlatform(k as Platform);
          setPage(1);
        }}
        tabs={[
          { key: "twitter", label: "X posts" },
          { key: "linkedin", label: "LinkedIn posts" },
        ]}
      />
      <Posts
        platform={platform}
        paged={posts}
        onPage={setPage}
        onChanged={() => void refreshPosts()}
      />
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

  async function connect(app: Platform) {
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
  }

  if (loading) return <Spinner className="py-6" />;

  return (
    <section className="mb-6">
      {error && <p className="mb-3 text-sm text-bad">{error}</p>}
      <div className="grid gap-3 sm:grid-cols-2">
        {(accounts ?? []).map((a) => {
          const active = a.connections.filter((c) => c.status === "ACTIVE");
          const waiting = a.connections.some((c) => c.status !== "ACTIVE");
          return (
            <Card key={a.app} className="flex flex-wrap items-center justify-between gap-3 p-4">
              <div className="min-w-0">
                <p className="font-medium text-ink">{a.name}</p>
                <p className="truncate text-xs text-sub">
                  {active.length
                    ? active.map((c) => c.label ?? c.connectionId).join(", ")
                    : waiting
                      ? "Waiting for sign-in"
                      : "Not connected"}
                </p>
              </div>
              <span className="flex items-center gap-2">
                {active.length > 0 && <Badge tone="good">Connected</Badge>}
                <Button
                  size="sm"
                  variant={active.length ? "outline" : undefined}
                  disabled={busy !== null}
                  onClick={() => void connect(a.app)}
                >
                  <Cable size={13} /> {busy === a.app ? "Opening sign-in…" : active.length ? "Connect another" : "Connect"}
                </Button>
              </span>
            </Card>
          );
        })}
      </div>
      <p className="mt-2 text-xs text-faint">
        Disconnect an account on the Connections screen. Posts made outside Meelu are not tracked.
      </p>
    </section>
  );
}

function Composer({
  accounts,
  onPublished,
}: {
  accounts: SocialAccount[] | null;
  onPublished: (platform: Platform) => void;
}) {
  const [platform, setPlatform] = useState<Platform>("twitter");
  const [text, setText] = useState("");
  const [visibility, setVisibility] = useState<"PUBLIC" | "CONNECTIONS">("PUBLIC");
  const [connectionId, setConnectionId] = useState<string>("");
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<SocialPost | null>(null);

  const connections = activeConnections(accounts, platform);
  const limit = PLATFORMS[platform].limit;
  const length = [...text.trim()].length;
  const chosen = connections.length > 1 ? connectionId || null : null;
  const ready = length > 0 && connections.length > 0 && (connections.length === 1 || chosen !== null);

  async function publish() {
    setBusy(true);
    setError(null);
    try {
      const post = await api<SocialPost>(`/api/v1/social/${platform}/posts`, {
        method: "POST",
        body: {
          text: text.trim(),
          connectionId: chosen,
          ...(platform === "linkedin" ? { visibility } : {}),
        },
      });
      setDone(post);
      setText("");
      setConfirming(false);
      onPublished(platform);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not publish the post");
      setConfirming(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="mb-6 p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-display text-lg text-ink">New post</h2>
        <span className="flex gap-1">
          {(Object.keys(PLATFORMS) as Platform[]).map((p) => (
            <Button
              key={p}
              size="sm"
              variant={platform === p ? undefined : "ghost"}
              onClick={() => {
                setPlatform(p);
                setConnectionId("");
                setConfirming(false);
              }}
            >
              {PLATFORMS[p].label}
            </Button>
          ))}
        </span>
      </div>
      {connections.length === 0 ? (
        <p className="py-4 text-sm text-sub">
          Connect your {PLATFORMS[platform].label} account above to post from Meelu.
        </p>
      ) : (
        <>
          <label className="sr-only" htmlFor="social-text">Post text</label>
          <Textarea
            id="social-text"
            rows={5}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setConfirming(false);
              setDone(null);
            }}
            placeholder={`What do you want to say on ${PLATFORMS[platform].label}? Text only; links are fine.`}
          />
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <span className="flex flex-wrap items-center gap-2">
              {connections.length > 1 && (
                <Select
                  className="w-48"
                  aria-label="Account"
                  value={connectionId}
                  onChange={(e) => setConnectionId(e.target.value)}
                >
                  <option value="">Pick an account</option>
                  {connections.map((c) => (
                    <option key={c.connectionId} value={c.connectionId}>
                      {c.label ?? c.connectionId}
                    </option>
                  ))}
                </Select>
              )}
              {platform === "linkedin" && (
                <Select
                  className="w-44"
                  aria-label="Who can see it"
                  value={visibility}
                  onChange={(e) => setVisibility(e.target.value as "PUBLIC" | "CONNECTIONS")}
                >
                  <option value="PUBLIC">Anyone</option>
                  <option value="CONNECTIONS">Connections only</option>
                </Select>
              )}
              <span className={`text-xs tabular-nums ${length > limit ? "text-bad" : "text-faint"}`}>
                {length} / {limit}
                {platform === "twitter" && length > limit && " — only X Premium accounts can post this long"}
              </span>
            </span>
            {confirming ? (
              <span className="flex items-center gap-2">
                <span className="text-xs text-sub">Posts publicly now, under your account.</span>
                <Button size="sm" variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
                  Cancel
                </Button>
                <Button size="sm" disabled={busy} onClick={() => void publish()}>
                  {busy ? "Publishing…" : `Publish on ${PLATFORMS[platform].label}`}
                </Button>
              </span>
            ) : (
              <Button size="sm" disabled={!ready} onClick={() => setConfirming(true)}>
                <Send size={13} /> Publish
              </Button>
            )}
          </div>
        </>
      )}
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
      {done && (
        <p className="mt-2 text-sm text-good">
          Published.{" "}
          {done.url && (
            <a href={done.url} target="_blank" rel="noreferrer" className="text-accent hover:text-accent-hi">
              Open the post
            </a>
          )}
        </p>
      )}
    </Card>
  );
}

function InsightCards({ onRan }: { onRan: () => void }) {
  const { launchTask } = useAgentTasks();
  const prompts = chips.insights();
  return (
    <section className="mb-6">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xs uppercase tracking-wide text-sub">Learn from your posts</h2>
        <span className="text-xs text-faint">Posts next to your Google Analytics visits.</span>
      </div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {prompts.map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() =>
              launchTask({
                title: `Social — ${p.label}`,
                endpoint: SOCIAL_ASK,
                emptyHint: p.blurb ?? p.label,
                suggestions: prompts,
                draft: {},
                autoStart: p.prompt,
                onCreated: onRan,
              })
            }
            className="group flex items-start gap-3 rounded-lg border border-edge bg-panel p-3 text-left transition hover:border-accent/40 hover:bg-accent-soft/40"
          >
            <span className="mt-0.5 rounded-md bg-accent-soft p-1.5 text-accent">
              <Sparkles size={14} />
            </span>
            <span className="min-w-0 flex-1">
              <span className="flex items-center gap-1 text-sm font-medium text-ink">
                {p.label}
                <ArrowRight
                  size={12}
                  className="opacity-0 transition group-hover:translate-x-0.5 group-hover:opacity-100"
                />
              </span>
              <span className="mt-0.5 block text-xs text-sub">{p.blurb}</span>
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}

function count(value?: number) {
  return value === undefined || value === null ? "—" : value.toLocaleString();
}

function Posts({
  platform,
  paged,
  onPage,
  onChanged,
}: {
  platform: Platform;
  paged: ReturnType<typeof usePagedApi<SocialPost>>;
  onPage: (update: (p: number) => number) => void;
  onChanged: () => void;
}) {
  const [open, setOpen] = useState<string | null>(null);
  const [removing, setRemoving] = useState<SocialPost | null>(null);
  const rows = paged.data?.data ?? [];
  const pagination = paged.data?.pagination;
  const isX = platform === "twitter";

  if (paged.loading && !paged.data) return <Spinner className="py-12" />;

  return (
    <Card className="overflow-hidden p-0">
      {paged.error && <p className="px-4 pt-3 text-sm text-bad">{paged.error}</p>}
      {rows.length === 0 ? (
        <p className="px-4 py-8 text-center text-sm text-sub">
          No {PLATFORMS[platform].label} posts yet. Posts you publish from Meelu show up here with their numbers.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-sub">
                <th className="px-4 py-2.5 font-medium">Post</th>
                <th className="px-3 py-2.5 font-medium">Posted</th>
                {isX && <th className="px-3 py-2.5 text-right font-medium">Impressions</th>}
                <th className="px-3 py-2.5 text-right font-medium">{isX ? "Likes" : "Reactions"}</th>
                {isX && <th className="px-3 py-2.5 text-right font-medium">Replies</th>}
                {isX && <th className="px-3 py-2.5 text-right font-medium">Reposts</th>}
                <th className="px-4 py-2.5 font-medium">Updated</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((p) => (
                <tr
                  key={p.id}
                  className="cursor-pointer border-t border-edge align-top hover:bg-panel2/50"
                  onClick={() => setOpen(p.id)}
                >
                  <td className="max-w-sm px-4 py-3">
                    <span className="line-clamp-2 text-ink">{p.text}</span>
                    {p.accountLabel && <span className="mt-0.5 block text-xs text-faint">{p.accountLabel}</span>}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3 text-sub">{formatRelative(p.postedAt)}</td>
                  {isX && <td className="px-3 py-3 text-right tabular-nums">{count(p.impressions)}</td>}
                  <td className="px-3 py-3 text-right tabular-nums">{count(p.likes)}</td>
                  {isX && <td className="px-3 py-3 text-right tabular-nums">{count(p.comments)}</td>}
                  {isX && <td className="px-3 py-3 text-right tabular-nums">{count(p.reposts)}</td>}
                  <td className="whitespace-nowrap px-4 py-3 text-xs text-sub">
                    {p.metricsError ? (
                      <Badge tone="warn">could not update</Badge>
                    ) : p.metricsRefreshedAt ? (
                      formatRelative(p.metricsRefreshedAt)
                    ) : (
                      "updating…"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pagination && pagination.total_pages > 1 && (
        <div className="flex items-center justify-between border-t border-edge px-4 py-3 text-xs text-sub">
          <span>
            Page {pagination.page} of {pagination.total_pages}
          </span>
          <span className="flex gap-2">
            <Button variant="outline" size="sm" disabled={!pagination.has_prev} onClick={() => onPage((n) => n - 1)}>
              Previous
            </Button>
            <Button variant="outline" size="sm" disabled={!pagination.has_next} onClick={() => onPage((n) => n + 1)}>
              Next
            </Button>
          </span>
        </div>
      )}

      {open && (
        <PostDetail
          platform={platform}
          postId={open}
          onClose={() => {
            setOpen(null);
            onChanged();
          }}
          onRemove={(p) => setRemoving(p)}
        />
      )}

      <ConfirmDelete
        open={removing !== null}
        onClose={() => setRemoving(null)}
        what={`Meelu's record of this post (the post stays on ${PLATFORMS[platform].label})`}
        onConfirm={async () => {
          if (!removing) return;
          await api(`/api/v1/social/${platform}/posts/${removing.id}`, { method: "DELETE" });
          setOpen(null);
          onChanged();
        }}
      />
    </Card>
  );
}

function PostDetail({
  platform,
  postId,
  onClose,
  onRemove,
}: {
  platform: Platform;
  postId: string;
  onClose: () => void;
  onRemove: (post: SocialPost) => void;
}) {
  const { data: post, error, refresh } = useApi<SocialPost>(`/api/v1/social/${platform}/posts/${postId}`);
  const [busy, setBusy] = useState(false);
  const [refreshError, setRefreshError] = useState<string | null>(null);
  const rechecked = useRef(false);

  useEffect(() => {
    if (!post || rechecked.current || !isStale(post)) return;
    rechecked.current = true;
    const timer = window.setTimeout(() => void refresh(), RECHECK_MS);
    return () => window.clearTimeout(timer);
  }, [post, refresh]);

  async function refreshNow() {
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
  }

  const isX = platform === "twitter";
  const stats = !post
    ? []
    : isX
      ? [
          { label: "Impressions", value: post.impressions },
          { label: "Likes", value: post.likes },
          { label: "Replies", value: post.comments },
          { label: "Reposts", value: post.reposts },
          { label: "Quotes", value: post.quotes },
          { label: "Bookmarks", value: post.bookmarks },
        ]
      : [{ label: "Reactions", value: post.likes }];

  return (
    <Modal open onClose={onClose} title={`${PLATFORMS[platform].label} post`}>
      {!post ? (
        error ? <p className="text-sm text-bad">{error}</p> : <Spinner className="py-8" />
      ) : (
        <div className="space-y-4">
          <p className="whitespace-pre-wrap text-sm text-ink">{post.text}</p>
          <p className="text-xs text-sub">
            Posted {new Date(post.postedAt).toLocaleString()}
            {post.accountLabel && ` by ${post.accountLabel}`}
            {post.visibility && ` · ${post.visibility === "PUBLIC" ? "anyone" : "connections only"}`}
          </p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {stats.map((s) => (
              <div key={s.label} className="rounded-lg border border-edge p-3">
                <div className="text-xs uppercase tracking-wide text-sub">{s.label}</div>
                <div className="mt-1 text-xl font-semibold tabular-nums text-ink">{count(s.value)}</div>
              </div>
            ))}
          </div>
          <p className="text-xs text-faint">
            {post.metricsRefreshedAt ? `Numbers from ${formatRelative(post.metricsRefreshedAt)}.` : "Fetching the numbers…"}
            {!isX && " LinkedIn shares only the reaction count of a personal post; comments, reposts and impressions are open to its approved partners only."}
          </p>
          {post.metricsError && <p className="text-xs text-warn">Last update failed: {post.metricsError}</p>}
          {refreshError && <p className="text-xs text-bad">{refreshError}</p>}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="flex gap-2">
              {post.url && (
                <a
                  href={post.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-sm text-accent hover:text-accent-hi"
                >
                  Open on {PLATFORMS[platform].label} <ExternalLink size={12} />
                </a>
              )}
            </span>
            <span className="flex gap-2">
              <Button size="sm" variant="outline" disabled={busy} onClick={() => void refreshNow()}>
                <RefreshCw size={13} /> {busy ? "Updating…" : "Update numbers"}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => onRemove(post)}>
                <Trash2 size={13} /> Stop tracking
              </Button>
            </span>
          </div>
        </div>
      )}
    </Modal>
  );
}
