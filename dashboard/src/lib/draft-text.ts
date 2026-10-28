"use client";

import { useCallback, useSyncExternalStore } from "react";

const PREFIX = "meelu-draft:";
const listeners = new Set<() => void>();

function read(key: string): string {
  try {
    return window.localStorage.getItem(PREFIX + key) ?? "";
  } catch {
    return "";
  }
}

function write(key: string, text: string) {
  try {
    if (text) window.localStorage.setItem(PREFIX + key, text);
    else window.localStorage.removeItem(PREFIX + key);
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

export function forgetDraftText(key: string) {
  write(key, "");
  listeners.forEach((notify) => notify());
}

export function useDraftText(key: string | null): [string, (text: string) => void] {
  const text = useSyncExternalStore(
    subscribe,
    () => (key ? read(key) : ""),
    () => "",
  );
  const setText = useCallback(
    (next: string) => {
      if (!key) return;
      write(key, next);
      listeners.forEach((notify) => notify());
    },
    [key],
  );
  return [text, setText];
}
