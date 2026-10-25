import { ENV_DEFAULTS, meeluAuthHeaders } from "../config.js";
import { apiFetch } from "../net.js";
import { blockedByBilling } from "./llm.js";

const SEARCH_TIMEOUT_MS = 120_000;
const MAX_QUERY_CHARS = 300;
const PROMPT_EXCERPT_CHARS = 700;
const DAY_MS = 24 * 60 * 60 * 1000;

function callSignal(target) {
  const timeout = AbortSignal.timeout(SEARCH_TIMEOUT_MS);
  return target?.signal ? AbortSignal.any([timeout, target.signal]) : timeout;
}

export function searchQueries(texts, limit) {
  const seen = new Map();
  for (const text of texts) {
    const clean = String(text ?? "").split(/\s+/).filter(Boolean).join(" ").slice(0, MAX_QUERY_CHARS);
    if (clean && !seen.has(clean.toLowerCase())) seen.set(clean.toLowerCase(), clean);
  }
  return [...seen.values()].slice(0, limit);
}

export async function searchOnce(query, { allowedDomains = [], excludedDomains = [] }, target) {
  const res = await apiFetch(`${ENV_DEFAULTS.meeluBaseUrl}/api/v1/providers/web-search`, {
    method: "POST",
    headers: {
      ...meeluAuthHeaders(target?.cookieHeader ?? ""),
      "content-type": "application/json",
      ...(target?.siteId ? { "x-meelu-site": target.siteId } : {}),
    },
    body: JSON.stringify({ query, allowedDomains, excludedDomains }),
    signal: callSignal(target),
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message = json?.error?.message ?? json?.message ?? `The web search failed (${res.status}).`;
    if (res.status === 402) blockedByBilling(message);
    throw new Error(message);
  }
  const results = (json?.data ?? json)?.results;
  return Array.isArray(results) ? results : [];
}

export async function searchAll(queries, domains, target) {
  const outcomes = await Promise.all(
    queries.map((query) =>
      searchOnce(query, domains, target).then(
        (results) => ({ results, error: null }),
        (err) => ({ results: [], error: err }),
      ),
    ),
  );
  const byUrl = new Map();
  for (const result of outcomes.flatMap((o) => o.results)) {
    const key = urlKey(result?.url);
    if (key && !byUrl.has(key)) byUrl.set(key, result);
  }
  const failed = outcomes.filter((o) => o.error);
  return {
    results: [...byUrl.values()],
    error: failed.length > 0 && failed.length === outcomes.length ? failed[0].error : null,
  };
}

export function urlKey(value) {
  try {
    const url = new URL(String(value ?? "").trim());
    const host = url.hostname.toLowerCase().replace(/^www\./, "");
    return `${host}${url.pathname.replace(/\/+$/, "")}`;
  } catch {
    return null;
  }
}

export function foundKeys(results) {
  return new Set(results.map((r) => urlKey(r.url)).filter(Boolean));
}

export function resultsBlock(results) {
  return results
    .map((r, i) =>
      [
        `[${i + 1}] ${r.url}`,
        r.title ? `Title: ${r.title}` : null,
        r.excerpt ? String(r.excerpt).slice(0, PROMPT_EXCERPT_CHARS) : null,
      ]
        .filter(Boolean)
        .join("\n"),
    )
    .join("\n\n");
}

export function postedDate(value, maxAgeDays, now) {
  const raw = String(value ?? "").trim();
  const at = /^\d{4}-\d{2}-\d{2}/.test(raw) ? Date.parse(raw.slice(0, 10)) : Number.NaN;
  if (Number.isNaN(at)) return { at: null, recent: true };
  return {
    at: new Date(at).toISOString(),
    recent: at <= now + DAY_MS && now - at <= maxAgeDays * DAY_MS,
  };
}
