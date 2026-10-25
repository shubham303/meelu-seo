import { apiFetch } from "./net.js";

const LOOPBACK = new Set(["localhost", "127.0.0.1", "[::1]"]);

function serverOrigin(input) {
  const raw = String(input ?? "").trim();
  if (!raw) throw new Error("Enter the address of your Meelu server.");
  let url;
  try {
    url = new URL(/^[a-z]+:\/\//i.test(raw) ? raw : `https://${raw}`);
  } catch {
    throw new Error(`${raw} is not a web address.`);
  }
  if (url.protocol === "http:" && !LOOPBACK.has(url.hostname)) {
    throw new Error("Use https:// for a server on another machine. Plain http is only for localhost.");
  }
  if (url.protocol !== "https:" && url.protocol !== "http:") {
    throw new Error("The address has to start with https://.");
  }
  return url.origin;
}

export async function describeServer(input) {
  const meeluBaseUrl = serverOrigin(input);
  let res;
  try {
    res = await apiFetch(`${meeluBaseUrl}/api/v1/server`, { signal: AbortSignal.timeout(8000) });
  } catch {
    throw new Error(`Could not reach ${meeluBaseUrl}. Check the address and that the server is running.`);
  }
  const payload = await res.json().catch(() => null);
  if (!res.ok || !payload?.data) {
    throw new Error(`${meeluBaseUrl} answered ${res.status}, so it does not look like a Meelu server.`);
  }
  const agentMcpUrl = payload.data.agentMcpUrl;
  if (typeof agentMcpUrl !== "string" || !agentMcpUrl) {
    throw new Error(
      `${meeluBaseUrl} does not say where its agent server is. Set AGENT_PUBLIC_URL on the server and restart it.`,
    );
  }
  return {
    meeluBaseUrl,
    agentMcpUrl: agentMcpUrl.replace(/\/?$/, "/"),
    billingEnabled: payload.data.billingEnabled !== false,
  };
}
