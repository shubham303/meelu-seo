"use client";

export function siteParam(value: string | string[] | null | undefined): string | null {
  const raw = (Array.isArray(value) ? value[0] : value)?.trim().toLowerCase() ?? "";
  if (!raw) return null;
  const host = raw.replace(/^https?:\/\//, "").split(/[/?#]/)[0].replace(/:\d+$/, "");
  return /^[a-z0-9.-]+\.[a-z]{2,}$/.test(host) ? host : null;
}

export function withSite(path: string, site: string | null): string {
  if (!site) return path;
  return `${path}${path.includes("?") ? "&" : "?"}site=${encodeURIComponent(site)}`;
}

export async function landingAfterSignIn(): Promise<string> {
  try {
    const res = await fetch("/api/v1/admin/me", { cache: "no-store" });
    if (!res.ok) return "/portal";
    const body = (await res.json()) as { data?: { admin?: boolean } };
    return body.data?.admin === true ? "/dashboard" : "/portal";
  } catch {
    return "/portal";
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
