"use client";

import type { MeeluSession } from "./auth";

interface SiteRow {
  domain: string;
}

export function siteParam(value: string | string[] | null | undefined): string | null {
  const raw = (Array.isArray(value) ? value[0] : value)?.trim().toLowerCase() ?? "";
  if (!raw) return null;
  const host = raw.replace(/^https?:\/\//, "").split(/[/?#]/)[0].replace(/:\d+$/, "");
  return /^[a-z0-9.-]+\.[a-z]{2,}$/.test(host) ? host : null;
}

function bare(host: string): string {
  return host.replace(/^www\./, "");
}

function onboardingPath(site: string | null): string {
  return site ? `/onboarding?site=${encodeURIComponent(site)}` : "/onboarding";
}

export function withSite(path: string, site: string | null): string {
  if (!site) return path;
  return `${path}${path.includes("?") ? "&" : "?"}site=${encodeURIComponent(site)}`;
}

export async function landingAfterSignIn(session: MeeluSession, site: string | null): Promise<string> {
  if (session.created) return onboardingPath(site);
  try {
    const res = await fetch("/api/v1/sites?page_size=100", { cache: "no-store" });
    if (!res.ok) return "/dashboard";
    const body = (await res.json()) as { data?: SiteRow[] };
    const domains = (body.data ?? []).map((s) => bare(s.domain));
    if (domains.length === 0) return onboardingPath(site);
    if (site && !domains.includes(bare(site))) return onboardingPath(site);
    return "/dashboard";
  } catch {
    return "/dashboard";
  }
}

export function googleErrorText(code: string | null): string | null {
  if (!code) return null;
  if (code === "unable_to_create_user" || code === "signup_disabled") {
    return "Google could not create a Meelu account for this email, either because it is not on this server's list or because Google has not confirmed it.";
  }
  if (code === "account_not_linked") {
    return "An account with this email exists, but you have not confirmed the address yet. Sign in with your password to confirm it, and then you can use Google.";
  }
  return "Google sign-in did not finish, so please try again.";
}

export function googleCallbacks(site: string | null, from: "/login" | "/signup") {
  return {
    callback: withSite("/login/finish", site),
    error: withSite(from, site),
  };
}
