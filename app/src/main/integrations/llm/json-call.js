import { resolveLlm } from "../../agent/runner.js";
import { ANTHROPIC_VERSION } from "./own-key.js";
import { apiFetch } from "../../net.js";

const MAX_OUTPUT_TOKENS = 4096;
const CALL_TIMEOUT_MS = 120_000;

let billingBlocked = () => {};

export function onBillingBlocked(listener) {
  billingBlocked = listener;
}
export function headersFor(gateway) {
  const shared = { "content-type": "application/json", "anthropic-version": ANTHROPIC_VERSION };
  if (gateway.ownKey) return { ...shared, "x-api-key": gateway.apiKey };
  return { ...shared, authorization: `Bearer ${gateway.apiKey}`, ...gateway.headers };
}

export async function jsonCall(system, prompt, target) {
  const { gateway, model, limits } = await resolveLlm(target);
  const res = await apiFetch(`${gateway.baseUrl}/v1/messages`, {
    method: "POST",
    headers: headersFor(gateway),
    body: JSON.stringify({
      model,
      max_tokens: Math.min(MAX_OUTPUT_TOKENS, limits?.output ?? MAX_OUTPUT_TOKENS),
      system,
      messages: [{ role: "user", content: prompt }],
      stream: true,
    }),
    signal: AbortSignal.timeout(CALL_TIMEOUT_MS),
  });
  if (!res.ok) {
    const payload = await res.json().catch(() => ({}));
    const message = payload?.error?.message || `The model call failed (${res.status}).`;
    if (res.status === 402) billingBlocked(message);
    throw new Error(message);
  }
  const { text, stopReason } = await streamedText(res);
  return jsonOfText(text, { cutOff: stopReason === "max_tokens" });
}

export function sseEvents(buffer) {
  const frames = buffer.split(/\r?\n\r?\n/);
  const rest = frames.pop() ?? "";
  const events = [];
  for (const frame of frames) {
    const data = frame
      .split(/\r?\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart())
      .join("\n");
    if (!data) continue;
    try {
      events.push(JSON.parse(data));
    } catch {}
  }
  return { events, rest };
}

async function streamedText(res) {
  const decoder = new TextDecoder();
  let buffer = "";
  let text = "";
  let stopReason = null;
  for await (const chunk of res.body) {
    buffer += decoder.decode(chunk, { stream: true });
    const { events, rest } = sseEvents(buffer);
    buffer = rest;
    for (const event of events) {
      if (event?.type === "error") {
        throw new Error(event.error?.message || "The model call failed.");
      }
      if (event?.type === "content_block_delta" && event.delta?.type === "text_delta") {
        text += event.delta.text ?? "";
      }
      if (event?.type === "message_delta" && event.delta?.stop_reason) {
        stopReason = event.delta.stop_reason;
      }
    }
  }
  return { text, stopReason };
}

export function jsonOf(payload) {
  return jsonOfText(
    (payload?.content ?? [])
      .filter((block) => block?.type === "text")
      .map((block) => block.text)
      .join(""),
    { cutOff: payload?.stop_reason === "max_tokens" },
  );
}

export function completePart(text) {
  const stack = [];
  let inString = false;
  let escaped = false;
  let safe = null;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (inString) {
      if (escaped) escaped = false;
      else if (ch === "\\") escaped = true;
      else if (ch === '"') inString = false;
      continue;
    }
    if (ch === '"') inString = true;
    else if (ch === "{" || ch === "[") stack.push(ch === "{" ? "}" : "]");
    else if (ch === "}" || ch === "]") {
      stack.pop();
      if (stack.length === 0) return text.slice(0, i + 1);
      if (stack.at(-1) === "]") safe = { end: i + 1, closers: [...stack].reverse().join("") };
    }
  }
  if (!safe) return null;
  return text.slice(0, safe.end) + safe.closers;
}

export function jsonOfText(text, { cutOff = false } = {}) {
  const raw = String(text ?? "").trim();
  const start = raw.indexOf("{");
  if (start === -1) throw new Error("The model returned no JSON object.");
  if (cutOff) {
    const part = completePart(raw.slice(start));
    if (part) return JSON.parse(part);
  }
  const end = raw.lastIndexOf("}");
  if (end <= start) throw new Error("The model returned no JSON object.");
  return JSON.parse(raw.slice(start, end + 1));
}
