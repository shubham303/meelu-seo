"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Settings2 } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Button, Card, Field, Input, Modal, Select, Spinner } from "@/components/ui";
import { Sparkline } from "@/components/charts";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import type { LocalKeyword, LocalLocation, LocalScan, LocalScanSchedule } from "@/lib/types";
import { formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/local";
import { useLocalDesk, useRefreshOnSync } from "../local-context";
import {
  GRID_SIZES,
  MAX_SPACING_M,
  MIN_SPACING_M,
  POLL_MS,
  SCHEDULE_LABEL,
  anyScanActive,
  parseCoordinate,
  pct,
  rankNumber,
  scheduleSentence,
  splitPastedPair,
} from "../lib";
import { ImportanceBadge, LocalTaskCards, ScanButton, ScanThumb, useClientPage } from "../widgets";

export default function LocalRankingsPage() {
  const { location } = useLocalDesk();
  const id = location?.id;
  const keywords = useApi<LocalKeyword[]>(id ? `/api/v1/local/locations/${id}/keywords` : null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  useRefreshOnSync(keywords.refresh);

  const rows = keywords.data ?? [];
  const scanned = rows.filter((k) => k.latestScan);
  const unscanned = rows.filter((k) => !k.latestScan);
  const running = anyScanActive(keywords.data);
  const refreshKeywords = keywords.refresh;

  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => void refreshKeywords(), POLL_MS);
    return () => window.clearInterval(timer);
  }, [running, refreshKeywords]);

  if (!location) return null;

  return (
    <PageEnter>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 text-[13px] text-sub">
        <span>
          {rows.length} search{rows.length === 1 ? "" : "es"} tracked
          {unscanned.length ? ` · ${unscanned.length} not scanned yet` : ""} · {location.scanGrid}×{location.scanGrid}{" "}
          grid, {location.scanSpacingM} m apart · {scheduleSentence(location.scanSchedule)}
        </span>
        <Button size="sm" variant="outline" onClick={() => setSettingsOpen(true)}>
          <Settings2 size={13} /> Scan settings
        </Button>
      </div>

      {keywords.loading && !keywords.data ? (
        <Spinner />
      ) : keywords.error && !keywords.data ? (
        <p className="text-sm text-bad">{keywords.error}</p>
      ) : rows.length === 0 ? (
        <Card>
          <p className="text-sm text-sub">
            No searches tracked yet. Ask Meelu to suggest the searches customers type into Google Maps. It checks each
            one at your centre before you pick which to scan.
          </p>
        </Card>
      ) : (
        <div className="space-y-6">
          {scanned.length > 0 && (
            <ScannedList keywords={scanned} location={location} onChanged={() => void refreshKeywords()} />
          )}
          {unscanned.length > 0 && (
            <UnscannedList keywords={unscanned} location={location} onChanged={() => void refreshKeywords()} />
          )}
        </div>
      )}

      <LocalTaskCards title="Ask Meelu" chips={chips.rankings()} onRan={() => void refreshKeywords()} />

      <SettingsDialog
        key={`${location.id}:${location.updatedAt}:${settingsOpen}`}
        open={settingsOpen}
        location={location}
        onClose={() => setSettingsOpen(false)}
      />
    </PageEnter>
  );
}

function ScannedList({
  keywords,
  location,
  onChanged,
}: {
  keywords: LocalKeyword[];
  location: LocalLocation;
  onChanged: () => void;
}) {
  const { shown, pager } = useClientPage(keywords, 10);
  return (
    <section>
      <div className="grid gap-3 md:grid-cols-2">
        {shown.map((k) => (
          <KeywordCard key={k.id} keyword={k} location={location} onChanged={onChanged} />
        ))}
      </div>
      {pager}
    </section>
  );
}

function KeywordCard({
  keyword,
  location,
  onChanged,
}: {
  keyword: LocalKeyword;
  location: LocalLocation;
  onChanged: () => void;
}) {
  const latest = keyword.latestScan;
  const history = usePagedApi<LocalScan>(
    `/api/v1/local/scans?locationId=${location.id}&keywordId=${keyword.id}&page_size=20`,
  );
  const refreshHistory = history.refresh;
  const latestStatus = latest?.status;
  useEffect(() => {
    void refreshHistory();
  }, [latestStatus, refreshHistory]);

  const done = (history.data?.data ?? []).filter((s) => s.status === "done" && s.solv != null);
  const series = done.map((s) => (s.solv ?? 0) * 100).reverse();
  const lastDone = done[0];

  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium text-ink">{keyword.text}</p>
          {keyword.importanceReason && <p className="mt-0.5 text-xs text-sub">{keyword.importanceReason}</p>}
        </div>
        <ImportanceBadge importance={keyword.importance} />
      </div>

      {lastDone ? (
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="grid grid-cols-3 gap-4 text-sm">
            <div>
              <p className="text-xs text-sub">Top 3 share</p>
              <p className="font-semibold tabular-nums text-ink">{pct(lastDone.solv)}</p>
            </div>
            <div>
              <p className="text-xs text-sub">Avg rank</p>
              <p className="font-semibold tabular-nums text-ink">{rankNumber(lastDone.atrp)}</p>
            </div>
            <div>
              <p className="text-xs text-sub">Rank where found</p>
              <p className="font-semibold tabular-nums text-ink">{rankNumber(lastDone.arp)}</p>
            </div>
          </div>
          <div className="flex items-end gap-3">
            <Sparkline data={series} width={120} height={32} />
            <Link href={`/dashboard/local/rankings/${lastDone.id}`} aria-label="Open map">
              <ScanThumb scan={lastDone} size="h-14 w-14" />
            </Link>
          </div>
        </div>
      ) : latest?.status === "error" ? (
        <p className="text-sm text-bad">{latest.error ?? "The last scan failed."}</p>
      ) : (
        <p className="text-sm text-sub">No finished scan yet.</p>
      )}

      <div className="mt-auto flex flex-wrap items-center justify-between gap-2 border-t border-edge pt-3 text-xs text-faint">
        <span className="flex items-center gap-2">
          {lastDone ? (
            <>
              <Link href={`/dashboard/local/rankings/${lastDone.id}`} className="text-accent hover:underline">
                Open map
              </Link>
              <span>{formatRelative(lastDone.finishedAt ?? lastDone.startedAt)}</span>
              {lastDone.fromCache && <Badge>from cache</Badge>}
            </>
          ) : null}
        </span>
        <ScanButton
          locationId={location.id}
          keywordId={keyword.id}
          grid={location.scanGrid}
          latest={latest}
          onStarted={onChanged}
        />
      </div>
    </Card>
  );
}

function UnscannedList({
  keywords,
  location,
  onChanged,
}: {
  keywords: LocalKeyword[];
  location: LocalLocation;
  onChanged: () => void;
}) {
  const { shown, pager } = useClientPage(keywords, 10);
  return (
    <Card className="p-0">
      <div className="border-b border-edge px-4 py-3.5">
        <h2 className="font-display text-lg text-ink">Not scanned yet</h2>
        <p className="text-xs text-faint">Each search was checked once at your centre. A scan maps the whole grid.</p>
      </div>
      <ul>
        {shown.map((k) => (
          <li
            key={k.id}
            className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-3 last:border-0"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <p className="text-sm font-medium text-ink">{k.text}</p>
                <ImportanceBadge importance={k.importance} />
              </div>
              <p className="mt-0.5 text-xs text-sub">
                {k.probedAt
                  ? `${k.probeRank != null ? `Rank at the centre: #${k.probeRank}` : "Rank at the centre: not in top 20"} · checked ${formatRelative(k.probedAt)}`
                  : "Not checked at the centre yet"}
              </p>
              {k.importanceReason && <p className="mt-0.5 text-xs text-faint">{k.importanceReason}</p>}
            </div>
            <ScanButton locationId={location.id} keywordId={k.id} grid={location.scanGrid} onStarted={onChanged} />
          </li>
        ))}
      </ul>
      {pager}
    </Card>
  );
}

function SettingsDialog({
  open,
  location,
  onClose,
}: {
  open: boolean;
  location: LocalLocation;
  onClose: () => void;
}) {
  const { refreshLocations } = useLocalDesk();
  const [grid, setGrid] = useState(String(location.scanGrid));
  const [spacing, setSpacing] = useState(String(location.scanSpacingM));
  const [schedule, setSchedule] = useState<LocalScanSchedule>(location.scanSchedule);
  const [lat, setLat] = useState(location.scanCenterLat != null ? String(location.scanCenterLat) : "");
  const [lng, setLng] = useState(location.scanCenterLng != null ? String(location.scanCenterLng) : "");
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
    const spacingM = Number(spacing);
    if (!Number.isInteger(spacingM) || spacingM < MIN_SPACING_M || spacingM > MAX_SPACING_M) {
      setError(`Spacing must be a whole number from ${MIN_SPACING_M} to ${MAX_SPACING_M} metres.`);
      return;
    }
    const scanCenterLat = parseCoordinate(lat);
    const scanCenterLng = parseCoordinate(lng);
    if ((lat.trim() && scanCenterLat === null) || (lng.trim() && scanCenterLng === null)) {
      setError("Latitude and longitude must be numbers.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api(`/api/v1/local/locations/${location.id}`, {
        method: "PATCH",
        body: { scanGrid: Number(grid), scanSpacingM: spacingM, scanSchedule: schedule, scanCenterLat, scanCenterLng },
      });
      await refreshLocations();
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The settings did not save.");
    } finally {
      setSaving(false);
    }
  };

  const span = ((Number(grid) - 1) * (Number(spacing) || 0)) / 1000;

  return (
    <Modal open={open} onClose={onClose} title="Scan settings">
      <div className="space-y-4">
        <Field label="Grid" hint="More points show more of the map and cost more per scan.">
          <Select value={grid} onChange={(e) => setGrid(e.target.value)}>
            {GRID_SIZES.map((g) => (
              <option key={g} value={g}>
                {g} × {g} ({g * g} points)
              </option>
            ))}
          </Select>
        </Field>
        <Field
          label="Spacing in metres"
          hint={`From ${MIN_SPACING_M} to ${MAX_SPACING_M}. The grid covers about ${span.toFixed(1)} km from edge to edge.`}
        >
          <Input
            type="number"
            min={MIN_SPACING_M}
            max={MAX_SPACING_M}
            step={100}
            value={spacing}
            onChange={(e) => setSpacing(e.target.value)}
          />
        </Field>
        <Field label="Scheduled scans" hint="Only high-importance searches are scanned on the schedule.">
          <Select value={schedule} onChange={(e) => setSchedule(e.target.value as LocalScanSchedule)}>
            {(Object.keys(SCHEDULE_LABEL) as LocalScanSchedule[]).map((s) => (
              <option key={s} value={s}>
                {SCHEDULE_LABEL[s]}
              </option>
            ))}
          </Select>
        </Field>
        <div>
          <p className="mb-1.5 text-xs font-medium text-sub">Centre</p>
          <p className="mb-2 text-xs text-faint">
            Leave both empty to use the profile&apos;s own address. In Google Maps, right-click the spot most of your
            customers are near and click the numbers at the top to copy them.
          </p>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Latitude">
              <Input
                value={lat}
                inputMode="decimal"
                placeholder={location.lat != null ? String(location.lat) : "51.5072"}
                onChange={(e) => onLat(e.target.value)}
              />
            </Field>
            <Field label="Longitude">
              <Input
                value={lng}
                inputMode="decimal"
                placeholder={location.lng != null ? String(location.lng) : "-0.1276"}
                onChange={(e) => setLng(e.target.value)}
              />
            </Field>
          </div>
        </div>
        {error && <p className="text-sm text-bad">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={() => void save()} disabled={saving}>
            {saving ? "Saving…" : "Save"}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
