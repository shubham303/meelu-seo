"use client";

import { createContext, useContext, useMemo, type ReactNode } from "react";

export type PlanKey = "free" | "starter" | "growth" | "pro";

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
  const deskKey = desks.join(",");
  const value = useMemo(() => access(plan, deskKey ? deskKey.split(",") : [], ai), [plan, deskKey, ai]);
  return <PlanContext.Provider value={value}>{children}</PlanContext.Provider>;
}

export function usePlan(): PlanAccess {
  return useContext(PlanContext);
}
