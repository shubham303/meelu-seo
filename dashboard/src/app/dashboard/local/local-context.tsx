"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { useApi, useCurrentSite } from "@/lib/use-api";
import type { LocalLocation } from "@/lib/types";
import { localBridge } from "./lib";

const PICK_KEY = "meelu.local.location.";
const pickListeners = new Set<() => void>();
const pickedInMemory = new Map<string, string>();

function readPicked(siteId: string | null): string | null {
  if (!siteId) return null;
  try {
    return localStorage.getItem(PICK_KEY + siteId) ?? pickedInMemory.get(siteId) ?? null;
  } catch {
    return pickedInMemory.get(siteId) ?? null;
  }
}

function subscribePicked(listener: () => void): () => void {
  pickListeners.add(listener);
  return () => pickListeners.delete(listener);
}

function usePickedLocation(siteId: string | null): [string | null, (id: string) => void] {
  const picked = useSyncExternalStore(subscribePicked, () => readPicked(siteId), () => null);
  const pick = useCallback(
    (id: string) => {
      if (!siteId) return;
      pickedInMemory.set(siteId, id);
      try {
        localStorage.setItem(PICK_KEY + siteId, id);
      } catch {}
      pickListeners.forEach((l) => l());
    },
    [siteId],
  );
  return [picked, pick];
}

interface LocalDesk {
  siteId: string | null;
  locations: LocalLocation[] | null;
  location: LocalLocation | null;
  loading: boolean;
  error: string | null;
  pickLocation: (id: string) => void;
  refreshLocations: () => Promise<void>;
  canSync: boolean;
  syncing: boolean;
  syncError: string | null;
  syncNote: string | null;
  sync: () => Promise<void>;
  connectAndSync: () => Promise<void>;
  onSynced: (listener: () => void) => () => void;
  announceChange: () => void;
}

const LocalDeskContext = createContext<LocalDesk | null>(null);

export function useLocalDesk(): LocalDesk {
  const desk = useContext(LocalDeskContext);
  if (!desk) throw new Error("useLocalDesk must be used inside the Local SEO desk.");
  return desk;
}

export function LocalDeskProvider({ children }: { children: ReactNode }) {
  const siteId = useCurrentSite();
  const { data: locations, loading, error, refresh } = useApi<LocalLocation[]>("/api/v1/local/locations");
  const [picked, pickLocation] = usePickedLocation(siteId);
  const [syncing, setSyncing] = useState(false);
  const [syncError, setSyncError] = useState<string | null>(null);
  const [syncNote, setSyncNote] = useState<string | null>(null);
  const syncedListeners = useRef(new Set<() => void>());

  const location = useMemo(() => {
    const rows = locations ?? [];
    return rows.find((l) => l.id === picked) ?? rows[0] ?? null;
  }, [locations, picked]);

  const onSynced = useCallback((listener: () => void) => {
    const set = syncedListeners.current;
    set.add(listener);
    return () => {
      set.delete(listener);
    };
  }, []);

  const announceChange = useCallback(() => {
    syncedListeners.current.forEach((l) => l());
  }, []);

  const sync = useCallback(async () => {
    const run = localBridge()?.localSync;
    if (!run || !siteId) return;
    setSyncing(true);
    setSyncError(null);
    setSyncNote(null);
    try {
      const res = await run({ siteId });
      if (res.error) setSyncError(res.error);
      else if (res.locations === 0) {
        setSyncNote("The sync found no Business Profile location for this website.");
      }
      await refresh();
      announceChange();
    } catch (e) {
      setSyncError(e instanceof Error ? e.message : "The sync failed.");
    } finally {
      setSyncing(false);
    }
  }, [siteId, refresh, announceChange]);

  const connectAndSync = useCallback(async () => {
    const connect = localBridge()?.connectGbp;
    if (!connect) return;
    setSyncError(null);
    setSyncNote(null);
    setSyncing(true);
    const res = await connect().catch((e: unknown) => ({
      error: e instanceof Error ? e.message : "Google sign-in failed.",
    }));
    setSyncing(false);
    if (res.error) {
      setSyncError(res.error);
      return;
    }
    await sync();
  }, [sync]);

  const value: LocalDesk = {
    siteId,
    locations,
    location,
    loading,
    error,
    pickLocation,
    refreshLocations: refresh,
    canSync: !!localBridge()?.localSync,
    syncing,
    syncError,
    syncNote,
    sync,
    connectAndSync,
    onSynced,
    announceChange,
  };

  return <LocalDeskContext.Provider value={value}>{children}</LocalDeskContext.Provider>;
}

export function useRefreshOnSync(...refreshers: Array<() => Promise<void>>) {
  const { onSynced } = useLocalDesk();
  const latest = useRef(refreshers);
  useEffect(() => {
    latest.current = refreshers;
  });
  useEffect(() => onSynced(() => latest.current.forEach((r) => void r())), [onSynced]);
}
