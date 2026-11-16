"use client";

import { useEffect, useMemo, useState } from "react";
import { ComposioNote } from "@/features/connected-apps/composio-note";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { FilterChip, Page, useAskMeelu } from "@/components/page";
import { PlainButton, ViewPanel, ViewTile } from "@/components/view-tiles";
import { Spinner, Switch } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { compact, pctChange, signedPct } from "@/lib/numbers";
import { cn, formatRelative } from "@/lib/utils";
import { plainChips } from "@/features/prompt-chips/lib";
import { BASE, LOCAL_ACTION, count, errorText } from "./lib";
import { PROFILE_FIELDS, ProfileTab, profileGaps } from "./profile";
import { ReviewCard } from "./review-card";
import { ReviewQr } from "./review-qr";
import type {
  AvailableLocation,
  LocalAccount,
  LocalLocation,
  LocalReview,
  LocalSuggestion,
  MetricsDay,
  SearchTerm,
  SyncResult,
} from "./types";

const TOOLKIT = "google_business_profile";
const STARTERS = plainChips([
  "What do people search before finding me?",
  "What is missing from my profile?",
  "Draft replies to my newest reviews",
]);
const DRAFT_REPLIES =
  "Draft a reply to every review that has no reply yet, in my voice: thank the person by name and answer what they said. Save each one as a draft for me to approve. Do not post any reply.";

type View = "" | "reviews" | "profile" | "actions" | "clicks";

function isoDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

function views(d: MetricsDay): number {
  return (
    (d.impressionsDesktopMaps ?? 0) +
    (d.impressionsDesktopSearch ?? 0) +
    (d.impressionsMobileMaps ?? 0) +
    (d.impressionsMobileSearch ?? 0)
  );
}

function sum(rows: MetricsDay[], pick: (d: MetricsDay) => number): number {
  return rows.reduce((a, d) => a + pick(d), 0);
}

function split(rows: MetricsDay[], days: number): { now: MetricsDay[]; before: MetricsDay[] } {
  const cut = isoDaysAgo(days);
  const floor = isoDaysAgo(days * 2);
  return {
    now: rows.filter((d) => d.day > cut),
    before: rows.filter((d) => d.day <= cut && d.day > floor),
  };
}

function change(now: number, before: number): string | null {
  const p = pctChange(now, before);
  return p === null ? null : signedPct(p);
}

export default function LocalPage() {
  const accounts = useApi<LocalAccount[]>(`${BASE}/accounts`);
  const locations = useApi<LocalLocation[]>(`${BASE}/locations`);
  const [chosen, setChosen] = useState<string | null>(null);
  const refreshAccounts = accounts.refresh;

  useEffect(() => {
    const onFocus = () => void refreshAccounts();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refreshAccounts]);

  const connected = (accounts.data ?? []).flatMap((a) => a.connections).some((c) => c.status === "ACTIVE");
  const list = locations.data ?? [];
  const location = list.find((l) => l.id === chosen) ?? list[0] ?? null;
  const loading = (accounts.loading && !accounts.data) || (locations.loading && !locations.data);
  const ready = Boolean(location);

  return (
    <PageEnter>
      <Page
        title="Local"
        subtitle="This is the Google Business Profile people see on Google Maps. Meelu checks it against your website and drafts replies to your reviews."
        askAction={ready ? LOCAL_ACTION : undefined}
        askTitle="Ask Meelu — Local"
        askChips={STARTERS}
        askHint="Ask what people search before they find you, what your profile is missing, or for help replying to reviews."
      >
        {loading ? (
          <Spinner />
        ) : locations.error && !locations.data ? (
          <p className="text-sm text-bad">{locations.error}</p>
        ) : !connected && list.length === 0 ? (
          <Connect accounts={accounts.data} onChanged={() => void refreshAccounts()} />
        ) : !location ? (
          <Setup onAdded={() => void locations.refresh()} />
        ) : (
          <>
            {list.length > 1 && (
              <div role="group" aria-label="Location" className="flex flex-wrap gap-2">
                {list.map((l) => (
                  <FilterChip key={l.id} active={l.id === location.id} onClick={() => setChosen(l.id)}>
                    {l.title}
                    {l.addressText ? ` · ${l.addressText}` : ""}
                  </FilterChip>
                ))}
              </div>
            )}
            <Location key={location.id} location={location} onChanged={() => void locations.refresh()} />
          </>
        )}
      </Page>
    </PageEnter>
  );
}

function Location({ location, onChanged }: { location: LocalLocation; onChanged: () => void }) {
  const ask = useAskMeelu();
  const [view, setView] = useState<View>("");
  const [qr, setQr] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  const metrics = useApi<MetricsDay[]>(
    `${BASE}/locations/${location.id}/metrics?start=${isoDaysAgo(168)}&end=${isoDaysAgo(1)}`,
  );
  const terms = usePagedApi<SearchTerm>(`${BASE}/locations/${location.id}/search-terms?page=1&page_size=50`);
  const waiting = usePagedApi<LocalReview>(
    `${BASE}/reviews?locationId=${location.id}&replied=false&page=1&page_size=5&v=${version}`,
  );
  const profileSuggestions = usePagedApi<LocalSuggestion>(
    `${BASE}/suggestions?state=open&kind=profile&page=1&page_size=5`,
  );
  const [skipped, setSkipped] = useState<Set<string>>(new Set());

  const rows = useMemo(() => metrics.data ?? [], [metrics.data]);
  const month = split(rows, 28);
  const actionsNow = sum(month.now, (d) => (d.calls ?? 0) + (d.directions ?? 0));
  const actionsBefore = sum(month.before, (d) => (d.calls ?? 0) + (d.directions ?? 0));
  const clicksNow = sum(month.now, (d) => d.websiteClicks ?? 0);
  const clicksBefore = sum(month.before, (d) => d.websiteClicks ?? 0);
  const gaps = profileGaps(location);
  const complete = Math.round(((PROFILE_FIELDS - gaps.length) / PROFILE_FIELDS) * 100);
  const termRows = terms.data?.data ?? [];
  const latestMonth = termRows[0]?.month;
  const latestTerms = termRows.filter((t) => t.month === latestMonth);
  const waitingRows = (waiting.data?.data ?? []).filter((r) => !skipped.has(r.id));

  const pick = (next: View) => setView((v) => (v === next ? "" : next));

  const sync = async () => {
    setSyncing(true);
    setNote(null);
    try {
      const r = await api<SyncResult>(`${BASE}/locations/${location.id}/sync`, { method: "POST" });
      setNote(
        r.errors.length
          ? `Updated with problems: ${r.errors.join("; ")}`
          : `Updated. ${r.reviews} new or edited reviews${r.changes ? `, ${r.changes} profile changes made on Google` : ""}.`,
      );
      setVersion((v) => v + 1);
      onChanged();
      void metrics.refresh();
      void terms.refresh();
    } catch (e) {
      setNote(errorText(e, "Could not update"));
    } finally {
      setSyncing(false);
    }
  };

  const draftReplies = () =>
    ask({
      askAction: LOCAL_ACTION,
      askTitle: "Draft review replies",
      askHint: "Meelu drafts a reply to each review, and you approve each one here before it posts.",
      autoStart: DRAFT_REPLIES,
      taskKey: `local:draft-replies:${location.id}`,
    });

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-edge bg-panel px-5 py-3.5">
        <div className="min-w-0">
          <div className="font-display text-lg font-bold text-ink">{location.title}</div>
          <div className="text-[13px] text-sub">
            {[location.primaryCategory, location.addressText ?? "No shop address"].filter(Boolean).join(" · ")}
          </div>
          <div className="mt-0.5 text-xs text-faint">
            {location.syncedAt ? `Updated from Google ${formatRelative(location.syncedAt)}` : "Meelu has not read it from Google yet"}
            {location.syncError && <span className="text-warn"> · Last update: {location.syncError}</span>}
            {note && <span className="text-sub"> · {note}</span>}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {location.mapsUri && (
            <a
              href={location.mapsUri}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-9 items-center gap-1 rounded-[10px] px-3 text-[13px] font-semibold text-accent-hi hover:bg-panel2"
            >
              Open on Google Maps <ExternalLink size={12} />
            </a>
          )}
          <PlainButton disabled={syncing} onClick={() => void sync()}>
            {syncing ? "Updating…" : "Update from Google"}
          </PlainButton>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <ViewTile
          label="Rating"
          value={location.averageRating != null ? `${location.averageRating.toFixed(1)} ★` : "—"}
          sub={`${count(location.reviewCount ?? 0)} reviews`}
          selected={view === "reviews"}
          onClick={() => pick("reviews")}
        />
        <ViewTile
          label="Profile complete"
          value={`${complete}%`}
          sub={gaps.length ? `${gaps.length} thing${gaps.length === 1 ? "" : "s"} missing` : "Nothing missing"}
          tone={gaps.length ? "warn" : "good"}
          selected={view === "profile"}
          onClick={() => pick("profile")}
        />
        <ViewTile
          label="Calls and directions"
          value={rows.length ? compact(actionsNow) : "—"}
          sub={rows.length ? `Last 28 days${change(actionsNow, actionsBefore) ? ` · ${change(actionsNow, actionsBefore)}` : ""}` : "Shows after the first update"}
          tone={actionsNow >= actionsBefore ? "good" : "bad"}
          selected={view === "actions"}
          onClick={() => pick("actions")}
        />
        <ViewTile
          label="Website clicks from Maps"
          value={rows.length ? compact(clicksNow) : "—"}
          sub={rows.length ? `Last 28 days${change(clicksNow, clicksBefore) ? ` · ${change(clicksNow, clicksBefore)}` : ""}` : "Shows after the first update"}
          tone={clicksNow >= clicksBefore ? "good" : "bad"}
          selected={view === "clicks"}
          onClick={() => pick("clicks")}
        />
      </div>

      {view === "reviews" && <ReviewsView location={location} version={version} onClose={() => setView("")} onChanged={() => setVersion((v) => v + 1)} />}
      {view === "profile" && (
        <ViewPanel
          title="Your profile vs your website"
          subtitle="See what Google shows today, what your website has that the profile is missing, and every change made to the profile."
          onClose={() => setView("")}
          closeLabel="Back to overview"
        >
          <div className="flex flex-col gap-5">
            <ProfileSuggestions rows={profileSuggestions.data?.data ?? []} />
            <ProfileTab location={location} onChanged={onChanged} />
          </div>
        </ViewPanel>
      )}
      {view === "actions" && <ActionsView rows={rows} onClose={() => setView("")} />}
      {view === "clicks" && <ClicksView rows={rows} terms={latestTerms} onClose={() => setView("")} />}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <section className="flex flex-col gap-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="font-display text-lg font-bold text-ink">Reviews waiting for a reply</h2>
            <button type="button" onClick={draftReplies} className="text-[13px] font-semibold text-accent-hi cursor-pointer">
              Draft replies with Meelu
            </button>
          </div>
          {waiting.loading && !waiting.data ? (
            <Spinner />
          ) : waitingRows.length === 0 ? (
            <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">Every review has a reply.</div>
          ) : (
            waitingRows.map((r) => (
              <ReviewCard
                key={`${r.id}:${r.replyDraft ?? ""}`}
                review={r}
                onChanged={() => setVersion((v) => v + 1)}
                onSkip={() => setSkipped((s) => new Set(s).add(r.id))}
              />
            ))
          )}
          {(waiting.data?.pagination.total ?? 0) > 5 && (
            <button type="button" onClick={() => setView("reviews")} className="w-fit text-[13px] font-semibold text-accent-hi cursor-pointer">
              See all {waiting.data?.pagination.total} reviews without a reply
            </button>
          )}
        </section>

        <div className="flex flex-col gap-4">
          <AutoReply location={location} onChanged={onChanged} />

          <section className="rounded-2xl border border-edge bg-panel p-5">
            <h2 className="mb-2 font-display text-base font-bold text-ink">Missing from your profile</h2>
            {gaps.length === 0 && (profileSuggestions.data?.data ?? []).length === 0 ? (
              <p className="text-[13px] text-sub">Nothing missing that Meelu can see.</p>
            ) : (
              <div className="flex flex-col gap-2">
                {gaps.length > 0 && (
                  <div className="rounded-xl bg-bg p-3">
                    <div className="text-[13px] font-semibold text-ink">Empty on Google</div>
                    <div className="text-[13px] text-sub">Your profile has no {gaps.join(", ")}.</div>
                  </div>
                )}
                {(profileSuggestions.data?.data ?? []).slice(0, 3).map((s) => (
                  <div key={s.id} className="rounded-xl bg-bg p-3">
                    <div className="text-[13px] font-semibold text-ink">{s.title}</div>
                    <div className="line-clamp-2 text-[13px] text-sub">{s.evidence}</div>
                  </div>
                ))}
                {(profileSuggestions.data?.pagination.total ?? 0) > 0 && (
                  <Link href="/dashboard/suggestions?desk=local-seo" className="text-[13px] font-semibold text-accent-hi">
                    Review the {profileSuggestions.data?.pagination.total} suggestion
                    {profileSuggestions.data?.pagination.total === 1 ? "" : "s"}
                  </Link>
                )}
              </div>
            )}
          </section>

          <section className="rounded-2xl border border-edge bg-panel p-5">
            <h2 className="font-display text-base font-bold text-ink">What people searched</h2>
            <p className="mb-2 text-xs text-faint">
              {latestMonth
                ? `Your profile showed up for these searches in ${new Date(latestMonth).toLocaleDateString(undefined, { month: "long", year: "numeric" })}.`
                : ""}{" "}
              Google hides counts under 15.
            </p>
            <TermList terms={latestTerms.slice(0, 6)} loading={terms.loading && !terms.data} />
          </section>

          <section className="flex items-center justify-between gap-3 rounded-2xl border border-edge bg-panel p-5">
            <div>
              <div className="font-display text-base font-bold text-ink">Review QR code</div>
              <div className="text-[13px] text-sub">Print it and put it at your desk or on your receipts.</div>
            </div>
            <PlainButton onClick={() => setQr(true)}>Get the code</PlainButton>
          </section>
        </div>
      </div>
      {qr && <ReviewQr location={location} onClose={() => setQr(false)} />}
    </>
  );
}

function AutoReply({ location, onChanged }: { location: LocalLocation; onChanged: () => void }) {
  const [on, setOn] = useState(location.autoReply);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const change = async (next: boolean) => {
    setBusy(true);
    setError(null);
    setOn(next);
    try {
      await api(`${BASE}/locations/${location.id}`, { method: "PATCH", body: { autoReply: next } });
      onChanged();
    } catch (e) {
      setOn(!next);
      setError(errorText(e, "Could not save the setting"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <h2 className="font-display text-base font-bold text-ink">How Meelu replies to reviews</h2>
      <div className="mt-3 flex items-start justify-between gap-3">
        <span>
          <span className="block text-[14px] font-semibold text-ink">Post replies on my behalf</span>
          <span className="block text-[13px] text-sub">
            {on
              ? "On. Meelu writes a reply to each new review and posts it to Google without asking you."
              : "Off. Meelu only drafts replies here, and a reply posts when you click Approve and post. Turn this on if you want Meelu to post replies to Google itself."}
          </span>
        </span>
        <Switch on={on} onChange={(next) => void change(next)} label="Post review replies to Google automatically" disabled={busy} />
      </div>
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
    </section>
  );
}

function TermList({ terms, loading }: { terms: SearchTerm[]; loading: boolean }) {
  if (loading) return <Spinner />;
  if (terms.length === 0) return <p className="text-[13px] text-sub">No searches yet.</p>;
  return (
    <div className="flex flex-col">
      {terms.map((t) => (
        <div key={t.term} className="flex justify-between gap-3 border-b border-edge py-1.5 text-[13.5px] last:border-0">
          <span className="truncate text-ink">{t.term}</span>
          <span className="tabular-nums text-sub">
            {t.impressions != null ? count(t.impressions) : `< ${t.belowThreshold ?? 15}`}
          </span>
        </div>
      ))}
    </div>
  );
}

function ProfileSuggestions({ rows }: { rows: LocalSuggestion[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="flex flex-col gap-2">
      <div className="text-[13px] font-semibold text-ink">Where the profile and your website disagree</div>
      {rows.map((s) => (
        <div key={s.id} className="rounded-xl border border-[#fcd34d] bg-[#fffbeb] p-3">
          <div className="text-[13.5px] font-semibold text-ink">{s.title}</div>
          <div className="text-[13px] text-sub">{s.evidence}</div>
        </div>
      ))}
      <div className="flex flex-wrap items-center gap-2">
        <Link
          href="/dashboard/suggestions?desk=local-seo"
          className="inline-flex min-h-9 items-center rounded-[10px] bg-accent px-3.5 text-[13px] font-semibold text-white hover:bg-accent-hi"
        >
          Review the fixes
        </Link>
        <span className="text-[13px] text-faint">Nothing changes on Google until you approve each fix.</span>
      </div>
    </div>
  );
}

type ReviewFilter = "all" | "waiting" | "replied";

const REVIEW_FILTERS: Record<ReviewFilter, { label: string; query: string }> = {
  all: { label: "All", query: "" },
  waiting: { label: "Needs reply", query: "&replied=false" },
  replied: { label: "Replied", query: "&replied=true" },
};

function ReviewsView({
  location,
  version,
  onClose,
  onChanged,
}: {
  location: LocalLocation;
  version: number;
  onClose: () => void;
  onChanged: () => void;
}) {
  const [filter, setFilter] = useState<ReviewFilter>("all");
  const [size, setSize] = useState(10);
  const base = `${BASE}/reviews?locationId=${location.id}&v=${version}`;
  const list = usePagedApi<LocalReview>(`${base}&page=1&page_size=${size}${REVIEW_FILTERS[filter].query}`);
  const r1 = usePagedApi<LocalReview>(`${base}&rating=1&page=1&page_size=1`);
  const r2 = usePagedApi<LocalReview>(`${base}&rating=2&page=1&page_size=1`);
  const r3 = usePagedApi<LocalReview>(`${base}&rating=3&page=1&page_size=1`);
  const r4 = usePagedApi<LocalReview>(`${base}&rating=4&page=1&page_size=1`);
  const r5 = usePagedApi<LocalReview>(`${base}&rating=5&page=1&page_size=1`);
  const dist = [r5, r4, r3, r2, r1].map((r, i) => ({ stars: 5 - i, n: r.data?.pagination.total ?? 0 }));
  const most = Math.max(1, ...dist.map((d) => d.n));

  return (
    <ViewPanel title="All reviews" onClose={onClose} closeLabel="Back to overview">
      <div className="mb-4 grid gap-4 sm:grid-cols-[auto_minmax(0,1fr)]">
        <div className="pr-4">
          <div className="font-display text-[40px] font-bold leading-tight text-ink">
            {location.averageRating != null ? location.averageRating.toFixed(1) : "—"}
          </div>
          <div className="text-warn">★★★★★</div>
          <div className="text-[13px] text-faint">{count(location.reviewCount ?? 0)} reviews</div>
        </div>
        <div className="flex flex-col gap-1.5">
          {dist.map((d) => (
            <div key={d.stars} className="grid grid-cols-[28px_minmax(0,1fr)_40px] items-center gap-2 text-[13px]">
              <span className="text-sub">{d.stars}★</span>
              <div className="h-2 overflow-hidden rounded-full bg-panel2">
                <div className="h-full rounded-full bg-warn" style={{ width: `${(d.n / most) * 100}%` }} />
              </div>
              <span className="text-right tabular-nums text-faint">{d.n}</span>
            </div>
          ))}
        </div>
      </div>
      <div role="group" aria-label="Show reviews" className="mb-3 flex flex-wrap gap-2">
        {(Object.keys(REVIEW_FILTERS) as ReviewFilter[]).map((f) => (
          <FilterChip key={f} active={filter === f} onClick={() => setFilter(f)}>
            {REVIEW_FILTERS[f].label}
          </FilterChip>
        ))}
      </div>
      {list.loading && !list.data ? (
        <Spinner />
      ) : (list.data?.data ?? []).length === 0 ? (
        <p className="text-sm text-sub">No reviews here.</p>
      ) : (
        <div className="flex flex-col gap-3">
          {(list.data?.data ?? []).map((r) => (
            <ReviewCard key={`${r.id}:${r.reply ?? ""}:${r.replyDraft ?? ""}`} review={r} onChanged={onChanged} />
          ))}
        </div>
      )}
      {list.data?.pagination.has_next && (
        <PlainButton className="mt-3" onClick={() => setSize((n) => n + 10)}>
          Show more
        </PlainButton>
      )}
    </ViewPanel>
  );
}

function weekly(rows: MetricsDay[], weeks: number, pick: (d: MetricsDay) => number): number[] {
  const out: number[] = Array(weeks).fill(0);
  const today = new Date();
  for (const d of rows) {
    const age = Math.floor((today.getTime() - new Date(`${d.day}T00:00:00`).getTime()) / 86_400_000);
    const w = weeks - 1 - Math.floor(age / 7);
    if (w >= 0 && w < weeks) out[w] += pick(d);
  }
  return out;
}

function Stat({ label, value, sub }: { label: string; value: string; sub?: string | null }) {
  return (
    <div className="rounded-xl border border-edge bg-bg p-3">
      <div className="text-[13px] text-sub">{label}</div>
      <div className="font-display text-2xl font-bold text-ink">{value}</div>
      {sub && <div className="text-xs text-faint">{sub}</div>}
    </div>
  );
}

function ActionsView({ rows, onClose }: { rows: MetricsDay[]; onClose: () => void }) {
  const { now, before } = split(rows, 84);
  const calls = sum(now, (d) => d.calls ?? 0);
  const directions = sum(now, (d) => d.directions ?? 0);
  const seen = sum(now, views);
  const maps = sum(now, (d) => (d.impressionsDesktopMaps ?? 0) + (d.impressionsMobileMaps ?? 0));
  const callWeeks = weekly(rows, 12, (d) => d.calls ?? 0);
  const dirWeeks = weekly(rows, 12, (d) => d.directions ?? 0);
  const top = Math.max(1, ...callWeeks.map((c, i) => c + dirWeeks[i]));

  return (
    <ViewPanel
      title="Calls and directions"
      subtitle="This shows what people did after they saw your profile, comparing the last 12 weeks with the 12 weeks before. Google sends these numbers a few days late."
      onClose={onClose}
      closeLabel="Back to overview"
    >
      {rows.length === 0 ? (
        <p className="text-sm text-sub">No numbers yet. They will show here after the first update from Google.</p>
      ) : (
        <>
          <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Calls" value={compact(calls)} sub={change(calls, sum(before, (d) => d.calls ?? 0))} />
            <Stat
              label="Direction requests"
              value={compact(directions)}
              sub={change(directions, sum(before, (d) => d.directions ?? 0))}
            />
            <Stat label="Profile views" value={compact(seen)} sub={change(seen, sum(before, views))} />
            <Stat
              label="Seen on Maps vs Search"
              value={seen ? `${Math.round((maps / seen) * 100)} / ${100 - Math.round((maps / seen) * 100)}` : "—"}
              sub="percent"
            />
          </div>
          <div className="flex h-32 items-end gap-1.5" aria-label="Calls and directions per week">
            {callWeeks.map((c, i) => (
              <div key={i} className="flex flex-1 flex-col justify-end gap-0.5" title={`${c} calls, ${dirWeeks[i]} directions`}>
                <div className="rounded-t bg-[#a5b4fc]" style={{ height: `${(dirWeeks[i] / top) * 120}px` }} />
                <div className={cn("bg-accent", dirWeeks[i] === 0 && "rounded-t")} style={{ height: `${(c / top) * 120}px` }} />
              </div>
            ))}
          </div>
          <div className="mt-2 flex gap-4 text-xs text-faint">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-sm bg-accent" aria-hidden />
              Calls
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#a5b4fc]" aria-hidden />
              Directions
            </span>
          </div>
        </>
      )}
    </ViewPanel>
  );
}

function ClicksView({ rows, terms, onClose }: { rows: MetricsDay[]; terms: SearchTerm[]; onClose: () => void }) {
  const { now, before } = split(rows, 84);
  const clicks = sum(now, (d) => d.websiteClicks ?? 0);
  const seen = sum(now, views);
  return (
    <ViewPanel
      title="Website clicks from your profile"
      subtitle="This counts the people who clicked Website on your Google profile, comparing the last 12 weeks with the 12 weeks before."
      onClose={onClose}
      closeLabel="Back to overview"
    >
      {rows.length === 0 ? (
        <p className="text-sm text-sub">No numbers yet. They will show here after the first update from Google.</p>
      ) : (
        <div className="mb-4 grid gap-3 sm:grid-cols-3">
          <Stat label="Clicks to your site" value={compact(clicks)} sub={change(clicks, sum(before, (d) => d.websiteClicks ?? 0))} />
          <Stat label="Profile views" value={compact(seen)} />
          <Stat label="Clicked through" value={seen ? `${((clicks / seen) * 100).toFixed(1)}%` : "—"} sub="of profile views" />
        </div>
      )}
      <div className="text-[13px] font-semibold text-ink">What they searched before finding you</div>
      <TermList terms={terms.slice(0, 10)} loading={false} />
    </ViewPanel>
  );
}

function Connect({ accounts, onChanged }: { accounts: LocalAccount[] | null; onChanged: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const waiting = (accounts ?? []).flatMap((a) => a.connections).some((c) => c.status !== "ACTIVE");

  const connect = async () => {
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
      setError(errorText(e, "Could not start the sign-in"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="flex flex-col gap-3 rounded-2xl border border-edge bg-panel p-6">
      <span className="w-fit rounded-full bg-panel2 px-2.5 text-xs font-semibold leading-5 text-sub">Not connected yet</span>
      <h2 className="font-display text-xl font-bold text-ink">Connect your Google Business Profile</h2>
      <p className="text-sub">After you connect, Meelu can:</p>
      <ul className="flex flex-col gap-1.5 text-[14px] text-ink">
        <li>✓ Draft a reply to every new review</li>
        <li>✓ Find details your website has and your profile misses</li>
        <li>✓ Show what people searched before they found you</li>
        <li>✓ Tell you when someone changes your profile, Google included</li>
      </ul>
      {waiting && <p className="text-[13px] text-faint">Finish the sign-in in the other tab, then come back here.</p>}
      {error && <p className="text-sm text-bad">{error}</p>}
      <PlainButton variant="primary" className="min-h-10 w-fit" disabled={busy} onClick={() => void connect()}>
        {busy ? "Opening sign-in…" : "Connect with Google"}
      </PlainButton>
      <p className="text-[13px] text-faint">Meelu asks you before it posts or changes anything on Google.</p>
      <ComposioNote />
    </section>
  );
}

function Setup({ onAdded }: { onAdded: () => void }) {
  const available = useApi<AvailableLocation[]>(`${BASE}/available-locations`);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const add = async (l: AvailableLocation) => {
    setBusy(l.locationName);
    setError(null);
    try {
      await api(`${BASE}/locations`, {
        method: "POST",
        body: { accountName: l.accountName, locationName: l.locationName },
      });
      onAdded();
    } catch (e) {
      setError(errorText(e, "Could not add the business"));
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="rounded-2xl border border-edge bg-panel p-6">
      <h2 className="font-display text-lg font-bold text-ink">Pick the business for this website</h2>
      <p className="mt-1 text-[14px] text-sub">These are the businesses your Google account manages.</p>
      {available.loading && !available.data ? (
        <Spinner />
      ) : available.error ? (
        <p className="mt-4 text-sm text-bad">{available.error}</p>
      ) : (available.data ?? []).length === 0 ? (
        <p className="mt-4 text-sm text-sub">
          This Google account does not manage any business. Create or claim the business on Google Business Profile first,
          or connect the account that manages it in Settings.
        </p>
      ) : (
        <ul className="mt-4 divide-y divide-edge">
          {(available.data ?? []).map((l) => (
            <li key={l.locationName} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <span className="min-w-0">
                <span className="block font-semibold text-ink">{l.title}</span>
                <span className="block truncate text-xs text-sub">
                  {[l.addressText, l.websiteUri].filter(Boolean).join(" · ") || "No address on the profile"}
                </span>
              </span>
              <PlainButton variant="primary" disabled={busy !== null} onClick={() => void add(l)}>
                {busy === l.locationName ? "Adding…" : "Use this business"}
              </PlainButton>
            </li>
          ))}
        </ul>
      )}
      {error && <p className="mt-3 text-sm text-bad">{error}</p>}
    </section>
  );
}
