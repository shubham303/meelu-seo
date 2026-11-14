export const LOCAL_ASK = "/api/agent/ask-local-seo";
export const BASE = "/api/v1/local-seo";

export function count(value?: number | null): string {
  return value === undefined || value === null ? "—" : value.toLocaleString();
}

export function errorText(e: unknown, fallback: string): string {
  return e instanceof Error ? e.message : fallback;
}
