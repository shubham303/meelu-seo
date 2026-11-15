"use client";

import { createContext, useContext, useEffect, useMemo, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";

export type PlanKey = "free" | "starter" | "growth" | "pro";

export const PLAN_HREF = "/dashboard/settings?tab=plan";

export const CONTACT_EMAIL = "hello@meelu.tech";

const ROUTE_DESKS: { prefix: string; desks: string[] }[] = [
  { prefix: "/dashboard/suggestions", desks: ["seo", "technical-seo", "internal-links", "backlinks", "local-seo"] },
  { prefix: "/dashboard/insights", desks: ["analytics"] },
  { prefix: "/dashboard/search", desks: ["seo"] },
  { prefix: "/dashboard/competitors", desks: ["seo"] },
  { prefix: "/dashboard/traffic", desks: ["analytics"] },
  { prefix: "/dashboard/report", desks: ["seo", "analytics"] },
  { prefix: "/dashboard/backlinks", desks: ["backlinks"] },
  { prefix: "/dashboard/content", desks: ["content"] },
  { prefix: "/dashboard/ai-search", desks: ["geo"] },
  { prefix: "/dashboard/local", desks: ["local-seo"] },
  { prefix: "/dashboard/social", desks: ["social"] },
];

const ACTION_DESK: Record<string, string> = {
  "content-draft": "content",
  "profile-setup": "profile",
};

function routeDesks(href: string): string[] | null {
  const path = href.split(/[?#]/)[0];
  const hit = ROUTE_DESKS.find((r) => path === r.prefix || path.startsWith(`${r.prefix}/`));
  return hit ? hit.desks : null;
}

function deskOfEndpoint(endpoint: string): string | null {
  const action = endpoint.split("/").pop() ?? "";
  if (ACTION_DESK[action]) return ACTION_DESK[action];
  return action.startsWith("ask-") ? action.slice(4) : null;
}

export interface PlanAccess {
  plan: PlanKey;
  desks: string[];
  free: boolean;
  ai: boolean;
  hasDesk: (desk: string) => boolean;
  canOpen: (href: string) => boolean;
  canAsk: (endpoint: string) => boolean;
}

function access(plan: PlanKey, desks: string[], ai: boolean): PlanAccess {
  const deskSet = new Set(desks);
  const hasDesk = (desk: string) => deskSet.has(desk);
  return {
    plan,
    desks,
    free: plan === "free",
    ai,
    hasDesk,
    canOpen: (href) => {
      const needed = routeDesks(href);
      return needed === null || needed.some(hasDesk);
    },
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

export function PlanRouteGuard({ children }: { children: ReactNode }) {
  const { canOpen } = usePlan();
  const pathname = usePathname();
  const router = useRouter();
  const allowed = canOpen(pathname);

  useEffect(() => {
    if (!allowed) router.replace("/dashboard");
  }, [allowed, router]);

  return allowed ? <>{children}</> : null;
}
