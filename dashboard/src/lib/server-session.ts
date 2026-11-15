import "server-only";
import type { PlanKey } from "@/features/plan/plan";

const API = process.env.MEELU_API_URL ?? "http://localhost:8100";

export interface SessionUser {
  id: string;
  plan: PlanKey;
  desks: string[];
  ai: boolean;
}

const PLAN_KEYS: PlanKey[] = ["free", "starter", "growth", "pro"];

function strings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
}

export async function sessionUser(token: string | null | undefined): Promise<SessionUser | null> {
  if (!token) return null;
  try {
    const res = await fetch(`${API}/api/auth/me`, {
      headers: { cookie: `meelu_session=${token}` },
      cache: "no-store",
    });
    if (!res.ok) return null;
    const body = (await res.json()) as { data?: { id?: string; plan?: unknown; desks?: unknown; ai?: unknown } };
    if (!body.data?.id) return null;
    const plan = PLAN_KEYS.find((k) => k === body.data?.plan) ?? "free";
    return { id: body.data.id, plan, desks: strings(body.data.desks), ai: body.data.ai === true };
  } catch {
    return null;
  }
}

export async function sessionIsAdmin(token: string | null | undefined): Promise<boolean> {
  if (!token) return false;
  try {
    const res = await fetch(`${API}/api/v1/admin/me`, {
      headers: { cookie: `meelu_session=${token}` },
      cache: "no-store",
    });
    if (!res.ok) return false;
    const body = (await res.json()) as { data?: { admin?: boolean } };
    return body.data?.admin === true;
  } catch {
    return false;
  }
}

export async function sessionSiteCount(token: string | null | undefined): Promise<number | null> {
  if (!token) return null;
  try {
    const res = await fetch(`${API}/api/v1/sites?page_size=1`, {
      headers: { cookie: `meelu_session=${token}` },
      cache: "no-store",
    });
    if (!res.ok) return null;
    const body = (await res.json()) as { pagination?: { total?: number } };
    return typeof body.pagination?.total === "number" ? body.pagination.total : null;
  } catch {
    return null;
  }
}
