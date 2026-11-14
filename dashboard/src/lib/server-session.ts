import "server-only";

const API = process.env.MEELU_API_URL ?? "http://localhost:8100";

export async function sessionUserId(token: string | null | undefined): Promise<string | null> {
  if (!token) return null;
  try {
    const res = await fetch(`${API}/api/auth/me`, {
      headers: { cookie: `meelu_session=${token}` },
      cache: "no-store",
    });
    if (!res.ok) return null;
    const body = (await res.json()) as { data?: { id?: string } };
    return body.data?.id ?? null;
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
