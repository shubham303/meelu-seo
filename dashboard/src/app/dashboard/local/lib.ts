import type { BadgeTone } from "@/components/ui";
import type {
  LocalImportance,
  LocalIssueSeverity,
  LocalKeyword,
  LocalLocation,
  LocalScan,
  LocalScanSchedule,
} from "@/lib/types";

export const LOCAL_ASK = "/api/agent/ask-local";
export const LOCAL_SETUP = "/api/agent/local-setup";

export const POINT_PRICE_USD = 0.0006;
export const CACHE_DAYS = 15;
export const MISS_RANK = 21;
export const GRID_SIZES = [5, 7, 9] as const;
export const MIN_SPACING_M = 200;
export const MAX_SPACING_M = 10000;
export const POLL_MS = 4000;

export interface LocalBridge {
  connectGbp?: () => Promise<{ ok?: true; error?: string }>;
  localSync?: (payload: { siteId: string }) => Promise<{ locations?: number; error?: string }>;
  getConnectors?: () => Promise<Record<string, unknown> | { error: string }>;
}

export function localBridge(): LocalBridge | undefined {
  if (typeof window === "undefined") return undefined;
  return (window as Window & { meeluAgent?: LocalBridge }).meeluAgent;
}

export const SCHEDULE_LABEL: Record<LocalScanSchedule, string> = {
  off: "Off",
  every_15_days: "Every 15 days",
  monthly: "Monthly",
};

export function scheduleSentence(schedule: LocalScanSchedule): string {
  if (schedule === "every_15_days") return "high-importance searches are scanned every 15 days";
  if (schedule === "monthly") return "high-importance searches are scanned monthly";
  return "scheduled scans are off";
}

export const IMPORTANCE_TONE: Record<LocalImportance, BadgeTone> = {
  high: "bad",
  medium: "warn",
  low: "neutral",
};

export const SEVERITY_TONE: Record<LocalIssueSeverity, BadgeTone> = {
  high: "bad",
  medium: "warn",
  low: "neutral",
};

const ISSUE_TAB: Record<string, { href: string; label: string }> = {
  scan_center_missing: { href: "/dashboard/local/rankings", label: "Map rankings" },
  unanswered_reviews: { href: "/dashboard/local/reviews", label: "Reviews" },
  reviews_stale: { href: "/dashboard/local/reviews", label: "Reviews" },
  google_edits: { href: "/dashboard/local/profile#changes", label: "Changes" },
};

export function issueLink(kind: string): { href: string; label: string } {
  return ISSUE_TAB[kind] ?? { href: "/dashboard/local/profile", label: "Profile" };
}

export function scanCostUsd(grid: number): number {
  return grid * grid * POINT_PRICE_USD;
}

export function formatCost(usd: number): string {
  return `$${(Math.round(usd * 100) / 100).toFixed(2)}`;
}

export function pct(share: number | null | undefined): string {
  if (share === null || share === undefined) return "—";
  return `${Math.round(share * 100)}%`;
}

export function rankNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return value.toFixed(1);
}

export function hasCentre(location: LocalLocation): boolean {
  const own = location.lat != null && location.lng != null;
  const set = location.scanCenterLat != null && location.scanCenterLng != null;
  return own || set;
}

export function isScanActive(scan: LocalScan | null | undefined): boolean {
  return scan?.status === "queued" || scan?.status === "running";
}

export function isScanRecent(scan: LocalScan | null | undefined): boolean {
  if (!scan || scan.status !== "done") return false;
  if (scan.fromCache) return true;
  const at = new Date(scan.finishedAt ?? scan.startedAt).getTime();
  return Date.now() - at < CACHE_DAYS * 24 * 60 * 60 * 1000;
}

export function anyScanActive(keywords: LocalKeyword[] | null | undefined): boolean {
  return (keywords ?? []).some((k) => isScanActive(k.latestScan));
}

export function rankBucket(rank: number | null | undefined): { label: string; className: string } {
  if (rank === null || rank === undefined || rank > 20) {
    return { label: "Not in top 20", className: "bg-panel2 text-faint border-edge2" };
  }
  if (rank <= 3) return { label: "1 to 3", className: "bg-good text-white border-good" };
  if (rank <= 10) return { label: "4 to 10", className: "bg-warn text-white border-warn" };
  return { label: "11 to 20", className: "bg-bad text-white border-bad" };
}

export const RANK_LEGEND = [1, 5, 15, null].map((r) => rankBucket(r));

export function businessKey(r: { placeId?: string | null; cid?: string | null; title: string }): string {
  return r.placeId || r.cid || r.title;
}

function titleCase(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
}

function clock(t: unknown): string {
  if (!t || typeof t !== "object") return "00:00";
  const { hours, minutes } = t as { hours?: number; minutes?: number };
  return `${String(hours ?? 0).padStart(2, "0")}:${String(minutes ?? 0).padStart(2, "0")}`;
}

function dateText(d: unknown): string | null {
  if (typeof d === "string") return d.slice(0, 10);
  if (d && typeof d === "object") {
    const { year, month, day } = d as { year?: number; month?: number; day?: number };
    if (year && month && day) {
      return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
        timeZone: "UTC",
      });
    }
  }
  return null;
}

export function labelOf(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") return String(value);
  if (Array.isArray(value)) return value.map(labelOf).join(", ");
  const o = value as Record<string, unknown>;
  const nested = (k: string) => o[k] as Record<string, unknown> | undefined;
  const label =
    o.displayName ??
    nested("label")?.displayName ??
    (nested("freeFormServiceItem")?.label as Record<string, unknown> | undefined)?.displayName ??
    o.placeName ??
    o.name ??
    o.label;
  if (typeof label === "string") return label;
  const structured = nested("structuredServiceItem")?.serviceTypeId;
  if (typeof structured === "string") {
    return structured.replace(/^job_type_id:/, "").replace(/_/g, " ");
  }
  return JSON.stringify(value);
}

export function formatHoursEntry(entry: unknown): string {
  if (entry && typeof entry === "object" && "openDay" in entry) {
    const p = entry as { openDay: string; closeDay?: string; openTime?: unknown; closeTime?: unknown };
    const day = titleCase(p.openDay);
    const close = p.closeDay && p.closeDay !== p.openDay ? `${titleCase(p.closeDay)} ` : "";
    return `${day} ${clock(p.openTime)}–${close}${clock(p.closeTime)}`;
  }
  return labelOf(entry);
}

export function formatSpecialHours(entry: unknown): string {
  if (entry && typeof entry === "object") {
    const p = entry as { startDate?: unknown; date?: unknown; closed?: boolean; openTime?: unknown; closeTime?: unknown };
    const when = dateText(p.startDate ?? p.date);
    if (when) return p.closed ? `${when}: closed` : `${when}: ${clock(p.openTime)}–${clock(p.closeTime)}`;
  }
  return labelOf(entry);
}

export function formatChangeValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (Array.isArray(value)) {
    if (value.length === 0) return "—";
    return value.map((v) => (v && typeof v === "object" && "openDay" in v ? formatHoursEntry(v) : labelOf(v))).join(", ");
  }
  return labelOf(value);
}

export function parseCoordinate(raw: string): number | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const n = Number(trimmed);
  return Number.isFinite(n) ? n : null;
}

export function splitPastedPair(raw: string): [string, string] | null {
  const parts = raw.split(",").map((p) => p.trim());
  if (parts.length !== 2 || !parts[0] || !parts[1]) return null;
  return [parts[0], parts[1]];
}

export function locationDraft(location: LocalLocation | null): Record<string, string | undefined> {
  return location ? { location: `"${location.title}" (id ${location.id})` } : {};
}
