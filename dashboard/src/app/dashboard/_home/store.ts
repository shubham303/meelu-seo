"use client";

import { useCallback, useMemo, useSyncExternalStore } from "react";

const HIDDEN_PREFIX = "meelu-home-hidden:";
const listeners = new Set<() => void>();

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string | null) {
  try {
    if (value === null) window.localStorage.removeItem(key);
    else window.localStorage.setItem(key, value);
  } catch {
    return;
  }
}

function subscribe(notify: () => void) {
  listeners.add(notify);
  return () => {
    listeners.delete(notify);
  };
}

function parseList(raw: string | null): string[] {
  if (!raw) return [];
  try {
    const value: unknown = JSON.parse(raw);
    return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
  } catch {
    return [];
  }
}

export function useHiddenConnections(siteId: string): [string[], (next: string[]) => void] {
  const key = HIDDEN_PREFIX + siteId;
  const raw = useSyncExternalStore(
    subscribe,
    () => read(key),
    () => null,
  );
  const hidden = useMemo(() => parseList(raw), [raw]);
  const save = useCallback(
    (next: string[]) => {
      write(key, next.length > 0 ? JSON.stringify(next) : null);
      listeners.forEach((notify) => notify());
    },
    [key],
  );
  return [hidden, save];
}
