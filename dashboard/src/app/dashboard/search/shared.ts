interface SearchTotals {
  clicks: number;
  impressions: number;
  ctr: number | null;
  position: number | null;
}

export interface SearchOverview {
  connected: boolean;
  property: string | null;
  hasData: boolean;
  operatingBlind: boolean;
  firstDay?: string;
  lastDay?: string;
  freshFrom?: string;
  indexation?: Record<string, number>;
  neverChecked?: number;
  active?: { id: string } | null;
}

export interface SeriesPoint {
  day: string;
  clicks: number;
  impressions: number;
  ctr: number | null;
  position: number | null;
}

export interface SeriesResponse {
  hasData: boolean;
  lastDay: string | null;
  days: number;
  series: { page: string | null; points: SeriesPoint[] }[];
  current?: SearchTotals;
  previous?: SearchTotals;
}

interface QueryRow {
  query: string;
  page: string | null;
  inlinks: number | null;
  clicks: number;
  prevClicks: number;
  impressions: number;
  position: number | null;
  prevPosition: number | null;
}

export interface QueriesResponse {
  rows: QueryRow[];
  total: number;
}

interface TrackedKeyword {
  keyword: string;
  position?: number | null;
  change?: number | null;
  url?: string | null;
  volume?: number | null;
  adsVolume?: number | null;
}

export interface TrackedOverview {
  locationCode: number;
  languageCode: string;
  markets: Array<{ locationCode: number; languageCode: string; country?: string }>;
  stats: { tracked: number; topTen: number; moved: number; notRanking: number };
  keywords: TrackedKeyword[];
}

export interface KeywordCluster {
  id: string;
  mainKeyword: string;
  keywords: string[];
  volume: number;
  adsVolume: number;
  difficulty: number | null;
}

export interface Competitor {
  id: string;
  domain: string;
  domainRank?: number;
  createdAt: string;
}

export interface SeoSuggestionRow {
  id: string;
  title: string;
  suggestion: string;
  evidence: string;
  urls: string[];
  keyword?: string | null;
  state: string;
}

export const SELECTED_COLORS = ["#0ea5e9", "#d946ef", "#84cc16"];
export const MAX_COMPARE_PAGES = 3;

const COUNTRY_NAMES = new Intl.DisplayNames(["en"], { type: "region" });

export function countryName(code: string | null | undefined): string {
  return code ? (COUNTRY_NAMES.of(code) ?? code) : "Unknown market";
}

export function shortPath(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname === "/" ? "/" : u.pathname;
  } catch {
    return url;
  }
}

export function stripSlash(url: string): string {
  return url.replace(/\/+$/, "");
}

export function normalizeKeyword(k: string): string {
  return k.toLowerCase().split(/\s+/).filter(Boolean).join(" ");
}

export function short(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1).replace(".0", "")}M`;
  if (n >= 1000) return `${(n / 1000).toFixed(1).replace(".0", "")}k`;
  return Math.round(n).toLocaleString("en-US");
}

export function percent(part: number, whole: number): string {
  return whole > 0 ? `${((part / whole) * 100).toFixed(1)}%` : "—";
}

export function downloadCsv(filename: string, header: string[], rows: (string | number | null | undefined)[][]) {
  const esc = (v: string | number | null | undefined) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const csv = [header, ...rows].map((r) => r.map(esc).join(",")).join("\n");
  const href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}
