"use client";

import { useSyncExternalStore } from "react";
import { api, useCurrentSite } from "@/lib/use-api";

export interface SerpResult {
  position: number;
  url: string;
  domain: string;
  title?: string | null;
  ours: boolean;
}

interface SerpResults {
  keyword: string;
  results: SerpResult[];
}

export interface Comparison {
  checkedAt: string;
  keywords: string[];
  results: Record<string, SerpResult[]>;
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
  const results: Record<string, SerpResult[]> = {};
  const failed: string[] = [];
  let done = 0;
  set(site, { comparison: runs.get(site)?.comparison ?? null, running: true, done, total: list.length });
  const queue = [...list];
  const worker = async () => {
    for (let k = queue.shift(); k !== undefined; k = queue.shift()) {
      try {
        const res = await api<SerpResults>("/api/v1/site/seo/serp-results", {
          method: "POST",
          body: { keyword: k, useCache: true, ...(locationCode ? { locationCode } : {}) },
        });
        results[k] = res.results;
      } catch {
        failed.push(k);
      }
      done += 1;
      set(site, { ...(runs.get(site) ?? IDLE), running: true, done, total: list.length });
    }
  };
  await Promise.all([worker(), worker(), worker()]);
  set(site, {
    comparison: { checkedAt: new Date().toISOString(), keywords: list, results, failed },
    running: false,
    done,
    total: list.length,
  });
}

export function positionOf(results: SerpResult[] | undefined, domain: string): SerpResult | null {
  const d = normalizeDomain(domain);
  return (results ?? []).find((r) => normalizeDomain(r.domain) === d || normalizeDomain(r.domain).endsWith(`.${d}`)) ?? null;
}

export function oursOf(results: SerpResult[] | undefined): SerpResult | null {
  return (results ?? []).find((r) => r.ours) ?? null;
}

export function topTenCounts(comparison: Comparison): Map<string, number> {
  const counts = new Map<string, number>();
  for (const k of comparison.keywords) {
    const seen = new Set<string>();
    for (const r of comparison.results[k] ?? []) {
      const d = r.ours ? "__you__" : normalizeDomain(r.domain);
      if (seen.has(d)) continue;
      seen.add(d);
      counts.set(d, (counts.get(d) ?? 0) + 1);
    }
  }
  return counts;
}
