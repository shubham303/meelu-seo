"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { showPaywall } from "@/features/plan/paywall-signal";
import { currentSiteId, setCurrentSite, siteHeader, subscribeToSite } from "./current-site";

export interface Pagination {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export class ApiError extends Error {
  status: number;
  code: string | null;

  constructor(message: string, status: number, code: string | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

type Paged<T, Extra = object> = Extra & {
  data: T[];
  pagination: Pagination;
  note?: string | null;
};

async function request(
  path: string,
  opts: { method?: string; body?: unknown } = {},
): Promise<Record<string, unknown>> {
  const site = siteHeader();
  const method = opts.method ?? "GET";
  const res = await fetch(path, {
    method,
    headers: {
      ...site,
      ...(opts.body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message = payload?.error?.message ?? `Request failed (${res.status})`;
    const stale = /^No website (\S+) in this workspace\.$/.exec(message);
    if (res.status === 404 && stale && stale[1] === currentSiteId()) {
      setCurrentSite(null);
    }
    if (res.status === 402 && method !== "GET") showPaywall();
    const code = typeof payload?.error?.code === "string" ? payload.error.code : null;
    throw new ApiError(message, res.status, code);
  }
  return payload;
}

export async function api<T = unknown>(
  path: string,
  opts: { method?: string; body?: unknown } = {},
): Promise<T> {
  const payload = await request(path, opts);
  return payload.data as T;
}

export async function apiPaged<T = unknown, Extra = object>(
  path: string,
): Promise<Paged<T, Extra>> {
  return (await request(path)) as unknown as Paged<T, Extra>;
}

export function useCurrentSite(): string | null {
  return useSyncExternalStore(
    subscribeToSite,
    currentSiteId,
    () => null,
  );
}

const CACHE_LIMIT = 300;
const cached = new Map<string, unknown>();
const listeners = new Map<string, Set<(value: unknown) => void>>();

function remember(key: string, value: unknown) {
  cached.delete(key);
  cached.set(key, value);
  if (cached.size > CACHE_LIMIT) cached.delete(cached.keys().next().value as string);
  listeners.get(key)?.forEach((notify) => notify(value));
}

function listen(key: string, notify: (value: unknown) => void) {
  const set = listeners.get(key) ?? new Set();
  set.add(notify);
  listeners.set(key, set);
  return () => {
    set.delete(notify);
    if (set.size === 0) listeners.delete(key);
  };
}

function useFetched<T>(
  kind: string,
  path: string | null,
  fetcher: (path: string) => Promise<T>,
) {
  const siteId = useCurrentSite();
  const key = path ? `${siteId ?? ""}|${kind}|${path}` : null;
  const hit = key !== null && cached.has(key);
  const [shownKey, setShownKey] = useState(key);
  const [data, setData] = useState<T | null>(() => (hit ? (cached.get(key) as T) : null));
  const [loading, setLoading] = useState(key !== null && !hit);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);
  if (shownKey !== key) {
    setShownKey(key);
    setData(hit ? (cached.get(key) as T) : null);
    setError(null);
    setLoading(key !== null && !hit);
  }

  const refresh = useCallback((): Promise<void> => {
    if (!path || !key) return Promise.resolve();
    const ticket = ++latest.current;
    return fetcher(path).then(
      (d) => {
        if (ticket !== latest.current) return;
        remember(key, d);
        setData(d);
        setError(null);
        setLoading(false);
      },
      (e: unknown) => {
        if (ticket !== latest.current) return;
        setError(e instanceof Error ? e.message : "Something went wrong");
        setLoading(false);
      },
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    if (!key) return;
    return listen(key, (value) => setData(value as T));
  }, [key]);

  return { data, loading, error, refresh };
}

export function useApi<T = unknown>(path: string | null) {
  return useFetched<T>("data", path, (p) => api<T>(p));
}

export function usePagedApi<T = unknown, Extra = object>(path: string | null) {
  return useFetched<Paged<T, Extra>>("paged", path, (p) => apiPaged<T, Extra>(p));
}
