"use client";

import { useEffect, useState } from "react";
import { ArrowRight, Cable, ExternalLink, MapPin, QrCode, RefreshCw, Sparkles, Star } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Button, Card, PageHeader, Select, Spinner, Tabs } from "@/components/ui";
import { api, useApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/local-seo";
import { AskButton } from "../ask-button";
import { useAgentTasks } from "../agent-tasks";
import { PerformanceTab } from "./performance";
import { PostsTab } from "./posts";
import { ProfileTab } from "./profile";
import { ReviewQr } from "./review-qr";
import { ReviewsTab } from "./reviews";
import { SuggestionsTab } from "./suggestions";
import { LOCAL_ASK } from "./lib";
import type { AvailableLocation, LocalAccount, LocalLocation, SyncResult } from "./types";

const TOOLKIT = "google_business_profile";

type Tab = "suggestions" | "reviews" | "profile" | "posts" | "performance";

export default function LocalSeoPage() {
  const accounts = useApi<LocalAccount[]>("/api/v1/local-seo/accounts");
  const locations = useApi<LocalLocation[]>("/api/v1/local-seo/locations");
  const [chosen, setChosen] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("suggestions");
  const [version, setVersion] = useState(0);
  const refreshAccounts = accounts.refresh;

  useEffect(() => {
    const onFocus = () => void refreshAccounts();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshAccounts]);

  const connected = (accounts.data ?? [])
    .flatMap((a) => a.connections)
    .some((c) => c.status === "ACTIVE");
  const list = locations.data ?? [];
  const location = list.find((l) => l.id === chosen) ?? list[0] ?? null;
  const changed = () => {
    setVersion((v) => v + 1);
    void locations.refresh();
  };

  return (
    <PageEnter>
      <PageHeader
        title="Local SEO"
        description="Your Google Business Profile in one place: keep it complete and consistent with your website, answer reviews, post updates, and see how people find you on Google Maps and Search. Nothing changes on Google until you approve it."
        actions={
          <AskButton
            title="Ask — Local SEO"
            endpoint={LOCAL_ASK}
            hint="Ask Meelu to audit your profile, suggest services, draft review replies or plan posts."
            suggestions={[...chips.audits(), ...chips.insights()]}
            onRan={changed}
          />
        }
      />

      {(accounts.loading && !accounts.data) || (locations.loading && !locations.data) ? (
        <Spinner className="py-12" />
      ) : !connected && list.length === 0 ? (
        <Connect accounts={accounts.data} onChanged={() => void refreshAccounts()} />
      ) : list.length === 0 ? (
        <Setup onAdded={changed} />
      ) : location ? (
        <>
          {list.length > 1 && (
            <Select
              className="mb-4 w-72"
              aria-label="Location"
              value={location.id}
              onChange={(e) => setChosen(e.target.value)}
            >
              {list.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.title} {l.addressText ? `— ${l.addressText}` : ""}
                </option>
              ))}
            </Select>
          )}
          <LocationHeader location={location} onSynced={changed} />
          <TaskCards onRan={changed} />
          <Tabs
            active={tab}
            onChange={(k) => setTab(k as Tab)}
            tabs={[
              { key: "suggestions", label: "Suggestions" },
              { key: "reviews", label: "Reviews", count: location.reviewCount ?? undefined },
              { key: "profile", label: "Profile" },
              { key: "posts", label: "Posts" },
              { key: "performance", label: "Performance" },
            ]}
          />
          {tab === "suggestions" && <SuggestionsTab key={version} location={location} />}
          {tab === "reviews" && <ReviewsTab key={version} location={location} />}
          {tab === "profile" && <ProfileTab key={version} location={location} onChanged={changed} />}
          {tab === "posts" && <PostsTab key={version} location={location} />}
          {tab === "performance" && <PerformanceTab key={version} location={location} />}
        </>
      ) : null}
    </PageEnter>
  );
}

function Connect({ accounts, onChanged }: { accounts: LocalAccount[] | null; onChanged: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const waiting = (accounts ?? []).flatMap((a) => a.connections).some((c) => c.status !== "ACTIVE");

  async function connect() {
    setBusy(true);
    setError(null);
    try {
      const link = await api<{ url: string }>("/api/v1/connected-apps", {
        method: "POST",
        body: { desk: "local-seo", app: TOOLKIT },
      });
      window.open(link.url, "_blank", "noopener");
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the sign-in");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="flex flex-col items-start gap-3 p-6">
      <span className="rounded-md bg-accent-soft p-2 text-accent">
        <MapPin size={18} />
      </span>
      <h2 className="font-display text-lg text-ink">Connect your Google Business Profile</h2>
      <p className="max-w-xl text-sm text-sub">
        Sign in with the Google account that manages your business on Google Maps. Meelu reads the profile, its reviews
        and its performance, and changes the profile, replies to a review or publishes a post only when you approve it.
      </p>
      {waiting && <p className="text-xs text-faint">Waiting for the sign-in to finish. Come back to this tab once it is done.</p>}
      {error && <p className="text-sm text-bad">{error}</p>}
      <Button disabled={busy} onClick={() => void connect()}>
        <Cable size={14} /> {busy ? "Opening sign-in…" : "Connect Google Business Profile"}
      </Button>
    </Card>
  );
}

function Setup({ onAdded }: { onAdded: () => void }) {
  const available = useApi<AvailableLocation[]>("/api/v1/local-seo/available-locations");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function add(l: AvailableLocation) {
    setBusy(l.locationName);
    setError(null);
    try {
      await api("/api/v1/local-seo/locations", {
        method: "POST",
        body: { accountName: l.accountName, locationName: l.locationName },
      });
      onAdded();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not add the location");
    } finally {
      setBusy(null);
    }
  }

  return (
    <Card className="p-6">
      <h2 className="font-display text-lg text-ink">Pick the business for this website</h2>
      <p className="mt-1 text-sm text-sub">These are the locations your Google account manages.</p>
      {available.loading && !available.data ? (
        <Spinner className="py-8" />
      ) : available.error ? (
        <p className="mt-4 text-sm text-bad">{available.error}</p>
      ) : (available.data ?? []).length === 0 ? (
        <p className="mt-4 text-sm text-sub">
          This Google account manages no business locations. Create or claim the business on Google Business Profile
          first, or connect the account that manages it on the Connections screen.
        </p>
      ) : (
        <ul className="mt-4 divide-y divide-edge">
          {(available.data ?? []).map((l) => (
            <li key={l.locationName} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <span className="min-w-0">
                <span className="block font-medium text-ink">{l.title}</span>
                <span className="block truncate text-xs text-sub">
                  {[l.addressText, l.websiteUri].filter(Boolean).join(" · ") || "No address on the profile"}
                </span>
              </span>
              <Button size="sm" disabled={busy !== null} onClick={() => void add(l)}>
                {busy === l.locationName ? "Adding…" : "Use this business"}
              </Button>
            </li>
          ))}
        </ul>
      )}
      {error && <p className="mt-3 text-sm text-bad">{error}</p>}
    </Card>
  );
}

function LocationHeader({ location, onSynced }: { location: LocalLocation; onSynced: () => void }) {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [qr, setQr] = useState(false);

  async function sync() {
    setBusy(true);
    setNote(null);
    try {
      const r = await api<SyncResult>(`/api/v1/local-seo/locations/${location.id}/sync`, { method: "POST" });
      setNote(
        r.errors.length
          ? `Synced with problems: ${r.errors.join("; ")}`
          : `Synced. ${r.reviews} new or edited reviews${r.changes ? `, ${r.changes} profile changes made on Google` : ""}.`,
      );
      onSynced();
    } catch (e) {
      setNote(e instanceof Error ? e.message : "Could not sync");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="mb-5 flex flex-wrap items-start justify-between gap-4 p-4">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="font-display text-xl text-ink">{location.title}</h2>
          {location.primaryCategory && <Badge>{location.primaryCategory}</Badge>}
          {location.openStatus && location.openStatus !== "OPEN" && <Badge tone="warn">{location.openStatus.toLowerCase().replaceAll("_", " ")}</Badge>}
        </div>
        <p className="mt-1 text-sm text-sub">{location.addressText ?? "No storefront address"}</p>
        <p className="mt-1 flex flex-wrap items-center gap-3 text-xs text-faint">
          {location.averageRating != null && (
            <span className="inline-flex items-center gap-1 text-ink">
              <Star size={12} className="fill-current text-warn" /> {location.averageRating.toFixed(1)}
              <span className="text-faint">({location.reviewCount ?? 0} reviews)</span>
            </span>
          )}
          <span>{location.syncedAt ? `Synced ${formatRelative(location.syncedAt)}` : "Not synced yet"}</span>
          {location.mapsUri && (
            <a href={location.mapsUri} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-accent hover:text-accent-hi">
              Open on Google Maps <ExternalLink size={11} />
            </a>
          )}
        </p>
        {location.syncError && <p className="mt-1 text-xs text-warn">Last sync: {location.syncError}</p>}
        {note && <p className="mt-1 text-xs text-sub">{note}</p>}
      </div>
      <span className="flex gap-2">
        <Button size="sm" variant="outline" onClick={() => setQr(true)}>
          <QrCode size={13} /> Review QR code
        </Button>
        <Button size="sm" variant="outline" disabled={busy} onClick={() => void sync()}>
          <RefreshCw size={13} className={busy ? "animate-spin" : undefined} /> {busy ? "Syncing…" : "Sync now"}
        </Button>
      </span>
      {qr && <ReviewQr location={location} onClose={() => setQr(false)} />}
    </Card>
  );
}

function TaskCards({ onRan }: { onRan: () => void }) {
  const { launchTask } = useAgentTasks();
  const prompts = chips.audits();
  return (
    <section className="mb-6">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xs uppercase tracking-wide text-sub">Let Meelu work on it</h2>
        <span className="text-xs text-faint">Meelu suggests and drafts; you approve every change.</span>
      </div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {prompts.map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() =>
              launchTask({
                title: `Local SEO — ${p.label}`,
                endpoint: LOCAL_ASK,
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
                <ArrowRight size={12} className="opacity-0 transition group-hover:translate-x-0.5 group-hover:opacity-100" />
              </span>
              <span className="mt-0.5 block text-xs text-sub">{p.blurb}</span>
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
