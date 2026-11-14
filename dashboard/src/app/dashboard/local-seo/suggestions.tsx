"use client";

import { useState } from "react";
import { Check, ExternalLink, Trash2, X } from "lucide-react";
import { Badge, Button, Card, ConfirmDelete, Input, Select, Spinner } from "@/components/ui";
import { api, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import { BASE, errorText } from "./lib";
import type { LocalLocation, LocalSuggestion } from "./types";

const STATES = { open: "Open", approved: "Approved", done: "Done", rejected: "Rejected" } as const;
const AREAS: Record<string, string> = {
  profile: "Profile",
  consistency: "Name, address, phone",
  categories: "Categories",
  services: "Services",
  website: "Website",
  reviews: "Reviews",
  posts: "Posts",
  social: "Social",
  hours: "Hours",
  photos: "Photos",
  other: "Other",
};
const PRIORITY_TONE = { p0: "bad", p1: "warn", p2: "accent", p3: "neutral" } as const;

export function SuggestionsTab({ location }: { location: LocalLocation }) {
  const [state, setState] = useState<keyof typeof STATES>("open");
  const [page, setPage] = useState(1);
  const list = usePagedApi<LocalSuggestion>(`${BASE}/suggestions?state=${state}&page=${page}&page_size=25`);
  const rows = (list.data?.data ?? []).filter((s) => !s.locationId || s.locationId === location.id);
  const pagination = list.data?.pagination;

  return (
    <section>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <Select
          className="w-40"
          aria-label="State"
          value={state}
          onChange={(e) => {
            setState(e.target.value as keyof typeof STATES);
            setPage(1);
          }}
        >
          {Object.entries(STATES).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </Select>
        <span className="text-xs text-faint">Run &ldquo;Audit my profile&rdquo; above to get suggestions with their evidence.</span>
      </div>
      {list.loading && !list.data ? (
        <Spinner className="py-12" />
      ) : rows.length === 0 ? (
        <Card className="p-8 text-center text-sm text-sub">
          {state === "open" ? "No open suggestions. Ask Meelu to audit the profile." : `No ${STATES[state].toLowerCase()} suggestions.`}
        </Card>
      ) : (
        <div className="space-y-3">
          {rows.map((s) => (
            <SuggestionCard key={s.id} suggestion={s} onChanged={() => void list.refresh()} />
          ))}
        </div>
      )}
      {pagination && pagination.total_pages > 1 && (
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="outline" size="sm" disabled={!pagination.has_prev} onClick={() => setPage((n) => n - 1)}>
            Previous
          </Button>
          <Button variant="outline" size="sm" disabled={!pagination.has_next} onClick={() => setPage((n) => n + 1)}>
            Next
          </Button>
        </div>
      )}
    </section>
  );
}

function SuggestionCard({ suggestion: s, onChanged }: { suggestion: LocalSuggestion; onChanged: () => void }) {
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [removing, setRemoving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function update(body: Record<string, unknown>) {
    setBusy(true);
    setError(null);
    try {
      await api(`${BASE}/suggestions/${s.id}`, { method: "PATCH", body });
      onChanged();
    } catch (e) {
      setError(errorText(e, "Could not update the suggestion"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={PRIORITY_TONE[s.priority as keyof typeof PRIORITY_TONE] ?? "neutral"}>{s.priority.toUpperCase()}</Badge>
        <Badge>{AREAS[s.area] ?? s.area}</Badge>
        <h4 className="font-medium text-ink">{s.title}</h4>
        <span className="ml-auto text-xs text-faint">{formatRelative(s.createdAt)}</span>
      </div>
      <p className="mt-2 whitespace-pre-wrap text-sm text-ink">{s.suggestion}</p>
      <p className="mt-2 whitespace-pre-wrap text-xs text-sub">
        <span className="font-medium">Evidence: </span>
        {s.evidence}
      </p>
      {(s.keyword || s.urls.length > 0) && (
        <p className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs">
          {s.keyword && <span className="text-sub">Keyword: {s.keyword}</span>}
          {s.urls.map((u) => (
            <a key={u} href={u} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-accent hover:text-accent-hi">
              {u.replace(/^https?:\/\//, "")} <ExternalLink size={10} />
            </a>
          ))}
        </p>
      )}
      {s.rejectionReason && <p className="mt-1 text-xs text-faint">Rejected: {s.rejectionReason}</p>}
      {rejecting ? (
        <div className="mt-3 flex gap-2">
          <Input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Why not? Meelu reads this next time." />
          <Button size="sm" variant="ghost" onClick={() => setRejecting(false)}>
            Cancel
          </Button>
          <Button size="sm" disabled={busy} onClick={() => void update({ state: "rejected", rejectionReason: reason || null })}>
            Reject
          </Button>
        </div>
      ) : (
        <div className="mt-3 flex flex-wrap gap-2">
          {s.state === "open" && (
            <Button size="sm" variant="outline" disabled={busy} onClick={() => void update({ state: "approved" })}>
              <Check size={12} /> Approve
            </Button>
          )}
          {s.state !== "done" && (
            <Button size="sm" variant="outline" disabled={busy} onClick={() => void update({ state: "done" })}>
              Mark done
            </Button>
          )}
          {s.state !== "rejected" && (
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => setRejecting(true)}>
              <X size={12} /> Reject
            </Button>
          )}
          {s.state !== "open" && (
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => void update({ state: "open" })}>
              Reopen
            </Button>
          )}
          <Button size="sm" variant="ghost" className="ml-auto" onClick={() => setRemoving(true)}>
            <Trash2 size={12} /> Delete
          </Button>
        </div>
      )}
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
      <ConfirmDelete
        open={removing}
        onClose={() => setRemoving(false)}
        what="this suggestion"
        onConfirm={async () => {
          await api(`${BASE}/suggestions/${s.id}`, { method: "DELETE" });
          onChanged();
        }}
      />
    </Card>
  );
}
