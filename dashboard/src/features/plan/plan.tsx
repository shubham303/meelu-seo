"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export type PlanKey = "free" | "starter" | "growth" | "pro";

const PLAN_KEYS: PlanKey[] = ["free", "starter", "growth", "pro"];

interface LivePlan {
  plan: PlanKey;
  desks: string[];
  ai: boolean;
}

async function fetchPlan(): Promise<LivePlan | null> {
  try {
    const res = await fetch("/api/auth/me", { cache: "no-store", credentials: "include" });
    if (!res.ok) return null;
    const body = (await res.json()) as { data?: { plan?: unknown; desks?: unknown; ai?: unknown } };
    const plan = PLAN_KEYS.find((k) => k === body.data?.plan);
    if (!plan) return null;
    const desks = Array.isArray(body.data?.desks) ? body.data.desks.filter((d): d is string => typeof d === "string") : [];
    return { plan, desks, ai: body.data?.ai === true };
  } catch {
    return null;
  }
}

export const PLAN_HREF = "/dashboard/settings?tab=plan";

export const CONTACT_EMAIL = "hello@meelu.tech";

const ACTION_DESK: Record<string, string> = {
  "content-draft": "content",
  "profile-setup": "profile",
};

function deskOfEndpoint(endpoint: string): string | null {
  const action = endpoint.split("/").pop() ?? "";
  if (ACTION_DESK[action]) return ACTION_DESK[action];
  return action.startsWith("ask-") ? action.slice(4) : null;
}

export interface PlanAccess {
  plan: PlanKey;
  free: boolean;
  ai: boolean;
  hasDesk: (desk: string) => boolean;
  canAsk: (endpoint: string) => boolean;
}

function access(plan: PlanKey, desks: string[], ai: boolean): PlanAccess {
  const deskSet = new Set(desks);
  const hasDesk = (desk: string) => deskSet.has(desk);
  return {
    plan,
    free: plan === "free",
    ai,
    hasDesk,
    canAsk: (endpoint) => {
      if (!ai) return false;
      const desk = deskOfEndpoint(endpoint);
      return desk === null || hasDesk(desk);
    },
  };
}

const PlanContext = createContext<PlanAccess>(access("free", [], false));

export function PlanProvider({
  plan,
  desks,
  ai,
  children,
}: {
  plan: PlanKey;
  desks: string[];
  ai: boolean;
  children: ReactNode;
}) {
  const [live, setLive] = useState<LivePlan | null>(null);
  useEffect(() => {
    const refresh = () => {
      void fetchPlan().then((next) => {
        if (next) setLive(next);
      });
    };
    refresh();
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, []);
  const current = live ?? { plan, desks, ai };
  const deskKey = current.desks.join(",");
  const value = useMemo(
    () => access(current.plan, deskKey ? deskKey.split(",") : [], current.ai),
    [current.plan, deskKey, current.ai],
  );
  return <PlanContext.Provider value={value}>{children}</PlanContext.Provider>;
}

export function usePlan(): PlanAccess {
  return useContext(PlanContext);
}
