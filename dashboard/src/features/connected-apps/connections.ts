"use client";

import { useEffect } from "react";
import { api, useApi, useCurrentSite } from "@/lib/use-api";

export interface AppConnection {
  connectionId: string;
  status: string;
  label?: string | null;
}

export interface AppConnections {
  desk: string;
  app: string;
  name: string;
  connections: AppConnection[];
}

const POLL_MS = 3000;

function isWaiting(status: string): boolean {
  return status === "INITIATED" || status === "INITIALIZING";
}

export function appState(app: AppConnections | null | undefined): "connected" | "waiting" | "off" {
  if (!app) return "off";
  if (app.connections.some((c) => c.status === "ACTIVE")) return "connected";
  if (app.connections.some((c) => isWaiting(c.status))) return "waiting";
  return "off";
}

export function useConnectedApps() {
  const site = useCurrentSite();
  const result = useApi<AppConnections[]>(site ? "/api/v1/connected-apps" : null);
  const { data, refresh } = result;
  const waiting = (data ?? []).some((a) => a.connections.some((c) => isWaiting(c.status)));

  useEffect(() => {
    const onFocus = () => void refresh();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [refresh]);

  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(() => void refresh(), POLL_MS);
    return () => clearInterval(timer);
  }, [waiting, refresh]);

  return result;
}

export async function connectApp(desk: string, app: string): Promise<void> {
  const link = await api<{ url: string }>("/api/v1/connected-apps", {
    method: "POST",
    body: { desk, app },
  });
  window.open(link.url, "_blank", "noopener");
}

export async function disconnectApp(connectionId: string): Promise<void> {
  await api(`/api/v1/connected-apps/${connectionId}`, { method: "DELETE" });
}
