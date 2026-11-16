"use client";

import { useSyncExternalStore } from "react";
import { api, useCurrentSite } from "@/lib/use-api";

export interface RankResult {
  position: number;
  url: string | null;
  domain: string;
  ours: boolean;
}

interface CompetitorComparison {
  keywords: string[];
  rankings: Record<string, { keyword: string; position: number; url: string | null }[]>;
  failed: string[];
}

export interface Comparison {
  checkedAt: string;
  keywords: string[];
  results: Record<string, RankResult[]>;
  failed: string[];
}

interface CompareRun {
  comparison: Comparison | null;
  running: boolean;
  done: number;
  total: number;
}

export const MAX_COMPARE_KEYWORDS = 20;

const IDLE: CompareRun = { comparison: null, running: false, done: 0, total: 0 };
const runs = new Map<string, CompareRun>();
const listeners = new Set<() => void>();

function set(site: string, run: CompareRun) {
  runs.set(site, run);
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useComparison(): CompareRun {
  const site = useCurrentSite();
  return useSyncExternalStore(
    subscribe,
    () => (site ? (runs.get(site) ?? IDLE) : IDLE),
    () => IDLE,
  );
}

export function normalizeDomain(domain: string): string {
  return domain.toLowerCase().replace(/^www\./, "");
}

export async function runComparison(site: string, keywords: string[], locationCode?: number) {
  const list = keywords.slice(0, MAX_COMPARE_KEYWORDS);
  set(site, { comparison: runs.get(site)?.comparison ?? null, running: true, done: 0, total: list.length });
  const results: Record<string, RankResult[]> = Object.fromEntries(list.map((k) => [k, []]));
  let failed: string[] = [];
  try {
    const res = await api<CompetitorComparison>("/api/v1/site/seo/competitors/compare", {
      method: "POST",
      body: { keywords: list, ...(locationCode ? { locationCode } : {}) },
    });
    for (const [domain, rows] of Object.entries(res.rankings)) {
      for (const r of rows) {
        const key = list.find((k) => k.toLowerCase().trim() === r.keyword) ?? r.keyword;
        (results[key] ??= []).push({ position: r.position, url: r.url, domain, ours: false });
      }
    }
    failed = res.failed;
  } catch {
    failed = ["every competitor"];
  }
  for (const k of Object.keys(results)) results[k].sort((a, b) => a.position - b.position);
  set(site, {
    comparison: { checkedAt: new Date().toISOString(), keywords: list, results, failed },
    running: false,
    done: list.length,
    total: list.length,
  });
}

export function positionOf(results: RankResult[] | undefined, domain: string): RankResult | null {
  const d = normalizeDomain(domain);
  return (results ?? []).find((r) => normalizeDomain(r.domain) === d || normalizeDomain(r.domain).endsWith(`.${d}`)) ?? null;
}

export function oursOf(results: RankResult[] | undefined): RankResult | null {
  return (results ?? []).find((r) => r.ours) ?? null;
}

export function topTenCounts(comparison: Comparison, yourPositions: Map<string, number | null>): Map<string, number> {
  const counts = new Map<string, number>();
  counts.set(
    "__you__",
    comparison.keywords.filter((k) => {
      const position = yourPositions.get(k.toLowerCase().trim());
      return position !== undefined && position !== null && position <= 10;
    }).length,
  );
  for (const k of comparison.keywords) {
    const seen = new Set<string>();
    for (const r of (comparison.results[k] ?? []).filter((x) => x.position <= 10)) {
      const d = r.ours ? "__you__" : normalizeDomain(r.domain);
      if (seen.has(d)) continue;
      seen.add(d);
      counts.set(d, (counts.get(d) ?? 0) + 1);
    }
  }
  return counts;
}
