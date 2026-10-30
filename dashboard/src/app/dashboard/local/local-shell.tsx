"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Check, Loader2, MapPin, RefreshCw } from "lucide-react";
import { Button, Card, Field, Input, PageHeader, Select, Spinner } from "@/components/ui";
import { api } from "@/lib/use-api";
import { useIsApp } from "@/lib/use-app-mode";
import type { LocalLocation } from "@/lib/types";
import { cn } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/local";
import { AskButton } from "@/app/dashboard/ask-button";
import { LocalDeskProvider, useLocalDesk } from "./local-context";
import { LOCAL_ASK, hasCentre, localBridge, locationDraft, parseCoordinate, splitPastedPair } from "./lib";

const TABS = [
  { href: "/dashboard/local", label: "Overview", exact: true },
  { href: "/dashboard/local/rankings", label: "Map rankings" },
  { href: "/dashboard/local/competitors", label: "Competitors" },
  { href: "/dashboard/local/reviews", label: "Reviews" },
  { href: "/dashboard/local/profile", label: "Profile" },
];

export function LocalShell({ children }: { children: ReactNode }) {
  return (
    <LocalDeskProvider>
      <ShellBody>{children}</ShellBody>
    </LocalDeskProvider>
  );
}

function ShellBody({ children }: { children: ReactNode }) {
  const isApp = useIsApp();
  const desk = useLocalDesk();
  const { locations, location, loading, error } = desk;
  const rows = locations ?? [];

  return (
    <div>
      <PageHeader
        title="Local SEO"
        description="Where your business shows on Google Maps, who ranks above it, and what your Business Profile and reviews say. Meelu checks and suggests. You make every change."
        actions={
          rows.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2">
              {rows.length > 1 && location && (
                <>
                  <label className="sr-only" htmlFor="local-location">
                    Location
                  </label>
                  <Select
                    id="local-location"
                    className="w-56"
                    value={location.id}
                    onChange={(e) => desk.pickLocation(e.target.value)}
                  >
                    {rows.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.title}
                        {l.address ? ` · ${l.address}` : ""}
                      </option>
                    ))}
                  </Select>
                </>
              )}
              {isApp && desk.canSync && (
                <Button variant="outline" onClick={() => void desk.sync()} disabled={desk.syncing}>
                  {desk.syncing ? <Loader2 size={14} className="animate-spin" /> : <RefreshCw size={14} />}
                  {desk.syncing ? "Syncing…" : "Sync now"}
                </Button>
              )}
              <AskButton
                title="Ask — Local SEO"
                hint="Ask who ranks above you and why, what to fix on your profile, or what your reviews say."
                suggestions={chips.ask()}
                draft={locationDraft(location)}
                endpoint={LOCAL_ASK}
              />
            </div>
          ) : undefined
        }
      />

      {(desk.syncError || desk.syncNote) && rows.length > 0 && (
        <p className={cn("mb-4 text-sm", desk.syncError ? "text-bad" : "text-sub")}>
          {desk.syncError ?? desk.syncNote}
        </p>
      )}

      {loading && !locations ? (
        <Spinner />
      ) : error && !locations ? (
        <p className="text-sm text-bad">{error}</p>
      ) : rows.length === 0 || !location ? (
        <SetupCard />
      ) : (
        <>
          {!hasCentre(location) && <CentreForm key={location.id} location={location} />}
          <TabNav />
          {children}
        </>
      )}
    </div>
  );
}

function TabNav() {
  const pathname = usePathname();
  return (
    <nav className="mb-5 flex flex-wrap items-center gap-1 border-b border-edge" aria-label="Local SEO">
      {TABS.map((t) => {
        const active = t.exact ? pathname === t.href : pathname.startsWith(t.href);
        return (
          <Link
            key={t.href}
            href={t.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "-mb-px border-b-2 px-3 py-2 text-sm transition-colors",
              active ? "border-accent text-ink" : "border-transparent text-sub hover:text-ink",
            )}
          >
            {t.label}
          </Link>
        );
      })}
    </nav>
  );
}

const BRINGS = [
  "Every location on the account that links to this website",
  "Calls, direction requests and website clicks, day by day",
  "Reviews, with reply drafts you edit and post yourself",
  "A change log of the profile, including edits Google made",
];

function SetupCard() {
  const isApp = useIsApp();
  const desk = useLocalDesk();
  return (
    <Card className="max-w-2xl">
      <div className="flex items-start gap-3">
        <div className="rounded-2xl bg-accent-soft p-2.5">
          <MapPin size={20} className="text-accent" />
        </div>
        <div className="min-w-0">
          <h2 className="font-display text-lg text-ink">Connect your Business Profile</h2>
          <p className="mt-1 text-sm text-sub">
            Meelu reads your Google Business Profile from this computer, the same way it reads Search Console. The
            sign-in stays on this device.
          </p>
        </div>
      </div>
      <ul className="mt-4 space-y-1.5 text-sm text-ink">
        {BRINGS.map((line) => (
          <li key={line} className="flex items-start gap-2">
            <Check size={14} className="mt-0.5 shrink-0 text-good" />
            {line}
          </li>
        ))}
      </ul>
      <p className="mt-4 text-sm text-sub">
        Meelu never edits the profile, posts updates or replies to reviews. It points at what it finds and you make
        each change in Google.
      </p>
      {desk.syncError && <p className="mt-3 text-sm text-bad">{desk.syncError}</p>}
      {desk.syncNote && <p className="mt-3 text-sm text-sub">{desk.syncNote}</p>}
      <div className="mt-5">
        {isApp && localBridgeReady() ? (
          <Button onClick={() => void desk.connectAndSync()} disabled={desk.syncing}>
            {desk.syncing ? <Loader2 size={14} className="animate-spin" /> : <MapPin size={14} />}
            {desk.syncing ? "Connecting and syncing…" : "Connect Business Profile"}
          </Button>
        ) : (
          <p className="text-sm text-faint">Connecting happens in the Meelu app, where the Google sign-in lives.</p>
        )}
      </div>
    </Card>
  );
}

function localBridgeReady(): boolean {
  return !!localBridge()?.connectGbp;
}

function CentreForm({ location }: { location: LocalLocation }) {
  const { refreshLocations } = useLocalDesk();
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onLat = (value: string) => {
    const pair = splitPastedPair(value);
    if (pair) {
      setLat(pair[0]);
      setLng(pair[1]);
    } else setLat(value);
  };

  const save = async () => {
    const scanCenterLat = parseCoordinate(lat);
    const scanCenterLng = parseCoordinate(lng);
    if (scanCenterLat === null || scanCenterLng === null) {
      setError("Enter both numbers, for example 51.5072 and -0.1276.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api(`/api/v1/local/locations/${location.id}`, {
        method: "PATCH",
        body: { scanCenterLat, scanCenterLng },
      });
      await refreshLocations();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The centre did not save.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card className="mb-5 border-warn/40 bg-warn/5">
      <h2 className="text-sm font-semibold text-ink">Needs a centre</h2>
      <p className="mt-1 text-sm text-sub">
        {location.title} hides its address, so map scans do not know where to start. In Google Maps, right-click the
        spot most of your customers are near and click the numbers at the top to copy them.
      </p>
      <div className="mt-3 grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <Field label="Latitude">
          <Input value={lat} inputMode="decimal" placeholder="51.5072" onChange={(e) => onLat(e.target.value)} />
        </Field>
        <Field label="Longitude">
          <Input value={lng} inputMode="decimal" placeholder="-0.1276" onChange={(e) => setLng(e.target.value)} />
        </Field>
        <Button onClick={() => void save()} disabled={saving || !lat.trim() || !lng.trim()}>
          {saving ? "Saving…" : "Save centre"}
        </Button>
      </div>
      {error && <p className="mt-2 text-sm text-bad">{error}</p>}
    </Card>
  );
}
