"use client";

import { useMemo } from "react";
import { useApi, usePagedApi } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import type { ChartMarker } from "./metric-chart";
import { pathOf } from "./suggestions";

interface PageVersion {
  id: string;
  url: string;
  capturedAt: string;
  changedFields: string[];
}

const CHANGE_WORDS: Record<string, string> = {
  status: "page status",
  body: "text",
  static: "text",
  title: "Google title",
  meta_description: "description",
  h1: "main heading",
  headings: "headings",
  canonical: "main address",
  robots: "Google visibility setting",
  redirect: "redirect",
  schema: "structured data",
  links: "links",
  new: "new page",
  returned: "page came back",
  removed: "page removed",
};

export const PAGE_CHANGE_COLOR = "#a5b4fc";

interface PageChangeDay {
  day: string;
  text: string;
}

function describe(versions: PageVersion[]): string {
  const pages = [...new Set(versions.map((v) => pathOf(v.url)))];
  const fields = [...new Set(versions.flatMap((v) => v.changedFields).map((f) => CHANGE_WORDS[f] ?? f))];
  const where = pages.length === 1 ? pages[0] : `${pages.length} pages (${pages.slice(0, 2).join(", ")}${pages.length > 2 ? "…" : ""})`;
  return `${where} changed: ${fields.slice(0, 3).join(", ")}`;
}

export function usePageChangeMarkers(labels: string[]) {
  const { data: site } = useApi<SiteProfile>("/api/v1/site");
  const first = labels[0] ?? null;
  const since = useMemo(() => {
    if (!site || !first) return null;
    const afterFirstCrawl = new Date(site.createdAt).getTime() + 86_400_000;
    const periodStart = new Date(`${first}T00:00:00Z`).getTime();
    return new Date(Math.max(afterFirstCrawl, periodStart)).toISOString();
  }, [site, first]);
  const { data } = usePagedApi<PageVersion>(
    since ? `/api/v1/site/page-versions?since=${encodeURIComponent(since)}&pageSize=100` : null,
  );

  return useMemo(() => {
    const byDay = new Map<string, PageVersion[]>();
    for (const v of data?.data ?? []) {
      const day = v.capturedAt.slice(0, 10);
      byDay.set(day, [...(byDay.get(day) ?? []), v]);
    }
    const index = new Map(labels.map((d, i) => [d, i]));
    const days: PageChangeDay[] = [];
    const markers: ChartMarker[] = [];
    for (const [day, versions] of [...byDay.entries()].sort(([a], [b]) => a.localeCompare(b))) {
      const at = index.get(day);
      if (at === undefined) continue;
      const text = describe(versions);
      days.push({ day, text });
      markers.push({ index: at, color: PAGE_CHANGE_COLOR, label: text });
    }
    return { markers, days };
  }, [data, labels]);
}
