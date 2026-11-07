"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, apiPaged } from "@/lib/use-api";

export interface CrawlView {
  jobId: string | null;
  state: string;
  active: boolean;
  trigger?: string | null;
  fetched: number;
  queued: number;
  discovered: number;
  error: string | null;
  stopReason: string | null;
  lastCrawledAt: string | null;
  pages: number;
}

export type Crawl = ReturnType<typeof useCrawl>;

interface CrawlStart {
  started: boolean;
  reason?: string | null;
  job?: { id: string } | null;
}

export function useCrawl(siteId: string | null, onSettled: () => void) {
  const [status, setStatus] = useState<CrawlView | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [stopping, setStopping] = useState(false);
  const [needsSitemap, setNeedsSitemap] = useState(false);
  const settled = useRef(onSettled);
  useEffect(() => {
    settled.current = onSettled;
  }, [onSettled]);

  const running = status?.active === true;

  const poll = useCallback(async () => {
    if (!siteId) return;
    try {
      const res = await apiPaged<unknown, { status: CrawlView }>("/api/v1/site/crawl-jobs?page_size=1");
      setStatus(res.status);
      return res.status;
    } catch {
      return undefined;
    }
  }, [siteId]);

  const [shownFor, setShownFor] = useState(siteId);
  if (shownFor !== siteId) {
    setShownFor(siteId);
    setStatus(null);
    setNote(null);
    setStopping(false);
    setNeedsSitemap(false);
  }

  useEffect(() => {
    void poll();
  }, [poll]);

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      void poll().then((s) => {
        if (s && !s.active) {
          setStopping(false);
          setNeedsSitemap(s.state === "failed" && /sitemap/i.test(s.error ?? ""));
          setNote(s.state === "failed" ? (s.error ?? "The crawl failed.") : null);
          settled.current();
        }
      });
    }, 4000);
    return () => clearInterval(id);
  }, [running, poll]);

  const start = useCallback(
    async (opts: { sitemapUrls?: string[] } = {}) => {
      setNote(null);
      setNeedsSitemap(false);
      try {
        const res = await api<CrawlStart>("/api/v1/site/crawl-jobs", {
          method: "POST",
          body: { trigger: "user", ...(opts.sitemapUrls?.length ? { sitemapUrls: opts.sitemapUrls } : {}) },
        });
        setStatus((s) => ({
          ...IDLE,
          lastCrawledAt: s?.lastCrawledAt ?? null,
          pages: s?.pages ?? 0,
          active: true,
          jobId: res.job?.id ?? null,
          state: "queued",
        }));
        void poll();
        return true;
      } catch (e) {
        setNote(e instanceof Error ? e.message : "The crawl could not be started.");
        void poll();
        return false;
      }
    },
    [poll],
  );

  const jobId = status?.jobId ?? null;
  const stop = useCallback(async () => {
    if (!jobId) return;
    setStopping(true);
    try {
      await api(`/api/v1/site/crawl-jobs/${jobId}`, { method: "DELETE" });
      setNote("Stopping — the pages already read are kept.");
    } catch (e) {
      setStopping(false);
      setNote(e instanceof Error ? e.message : "Could not stop the crawl.");
    }
  }, [jobId]);

  return { status, note, running, stopping, needsSitemap, start, stop, refresh: poll };
}

const IDLE: CrawlView = {
  jobId: null,
  state: "idle",
  active: false,
  trigger: null,
  fetched: 0,
  queued: 0,
  discovered: 0,
  error: null,
  stopReason: null,
  lastCrawledAt: null,
  pages: 0,
};
