"use client";

import { useState } from "react";
import { ExternalLink, Send, Trash2 } from "lucide-react";
import { Badge, Button, Card, ConfirmDelete, Input, Select, Spinner, Textarea } from "@/components/ui";
import { api, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import { BASE, errorText } from "./lib";
import type { LocalLocation, LocalPost } from "./types";

const LIMIT = 1500;
const ACTIONS: Record<string, string> = {
  "": "No button",
  LEARN_MORE: "Learn more",
  BOOK: "Book",
  ORDER: "Order online",
  SHOP: "Buy",
  SIGN_UP: "Sign up",
  CALL: "Call now",
};

export function PostsTab({ location }: { location: LocalLocation }) {
  const [page, setPage] = useState(1);
  const posts = usePagedApi<LocalPost>(`${BASE}/posts?locationId=${location.id}&page=${page}&page_size=20`);
  const [removing, setRemoving] = useState<LocalPost | null>(null);
  const rows = posts.data?.data ?? [];
  const pagination = posts.data?.pagination;
  const last = rows[0]?.postedAt;

  return (
    <section className="space-y-5">
      <Composer location={location} onPublished={() => void posts.refresh()} />
      <Card className="p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-lg text-ink">Posted from Meelu</h3>
          {last && <span className="text-xs text-faint">Last post {formatRelative(last)}. Profiles that post every week look active to customers.</span>}
        </div>
        {posts.loading && !posts.data ? (
          <Spinner className="py-6" />
        ) : rows.length === 0 ? (
          <p className="text-sm text-sub">No posts yet. Updates you publish from Meelu show up here.</p>
        ) : (
          <ul className="divide-y divide-edge">
            {rows.map((p) => (
              <li key={p.id} className="flex flex-wrap items-start justify-between gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <p className="whitespace-pre-wrap text-sm text-ink">{p.summary}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-faint">
                    {formatRelative(p.postedAt)}
                    {p.state && <Badge tone={p.state === "LIVE" ? "good" : "warn"}>{p.state.toLowerCase()}</Badge>}
                    {p.actionType && <span>Button: {ACTIONS[p.actionType] ?? p.actionType}</span>}
                    {p.searchUrl && (
                      <a href={p.searchUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-accent hover:text-accent-hi">
                        View on Google <ExternalLink size={11} />
                      </a>
                    )}
                  </p>
                </div>
                <Button size="sm" variant="ghost" onClick={() => setRemoving(p)}>
                  <Trash2 size={12} /> Delete
                </Button>
              </li>
            ))}
          </ul>
        )}
        {pagination && pagination.total_pages > 1 && (
          <div className="mt-3 flex justify-end gap-2">
            <Button variant="outline" size="sm" disabled={!pagination.has_prev} onClick={() => setPage((n) => n - 1)}>
              Previous
            </Button>
            <Button variant="outline" size="sm" disabled={!pagination.has_next} onClick={() => setPage((n) => n + 1)}>
              Next
            </Button>
          </div>
        )}
      </Card>
      <ConfirmDelete
        open={removing !== null}
        onClose={() => setRemoving(null)}
        what="this post from your Google Business Profile"
        onConfirm={async () => {
          if (!removing) return;
          await api(`${BASE}/posts/${removing.id}`, { method: "DELETE" });
          void posts.refresh();
        }}
      />
    </section>
  );
}

function Composer({ location, onPublished }: { location: LocalLocation; onPublished: () => void }) {
  const [summary, setSummary] = useState("");
  const [action, setAction] = useState("");
  const [url, setUrl] = useState(location.websiteUri ?? "");
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const needsUrl = action !== "" && action !== "CALL";
  const ready = summary.trim().length > 0 && summary.length <= LIMIT && (!needsUrl || url.trim().length > 0);

  async function publish() {
    setBusy(true);
    setError(null);
    try {
      await api(`${BASE}/locations/${location.id}/posts`, {
        method: "POST",
        body: { summary: summary.trim(), actionType: action || null, actionUrl: needsUrl ? url.trim() : null },
      });
      setSummary("");
      setAction("");
      onPublished();
    } catch (e) {
      setError(errorText(e, "Google did not accept the post"));
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  }

  return (
    <Card className="p-4">
      <h3 className="mb-3 font-display text-lg text-ink">New update on Google</h3>
      <Textarea
        rows={4}
        aria-label="Post text"
        value={summary}
        onChange={(e) => {
          setSummary(e.target.value);
          setConfirming(false);
        }}
        placeholder="What's new? An offer, a new service, an event, opening hours over the holidays…"
      />
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <Select className="w-40" aria-label="Button" value={action} onChange={(e) => setAction(e.target.value)}>
          {Object.entries(ACTIONS).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </Select>
        {needsUrl && <Input className="min-w-56 flex-1" aria-label="Button link" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://" />}
        <span className={`text-xs tabular-nums ${summary.length > LIMIT ? "text-bad" : "text-faint"}`}>
          {summary.length} / {LIMIT}
        </span>
        <span className="ml-auto flex items-center gap-2">
          {confirming ? (
            <>
              <span className="text-xs text-sub">Publishes on your profile now.</span>
              <Button size="sm" variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
                Cancel
              </Button>
              <Button size="sm" disabled={busy} onClick={() => void publish()}>
                {busy ? "Publishing…" : "Publish on Google"}
              </Button>
            </>
          ) : (
            <Button size="sm" disabled={!ready} onClick={() => setConfirming(true)}>
              <Send size={12} /> Publish
            </Button>
          )}
        </span>
      </div>
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
    </Card>
  );
}
