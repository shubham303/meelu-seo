"use client";

import { useState } from "react";
import { currentSiteId, siteHeader } from "@/lib/current-site";
import { readBillingBlock, setBillingBlock } from "@/lib/billing-block";
import { taskModel } from "@/features/llm-models/models";

interface AgentEvent {
  turnId: string;
  event: string;
  data: Record<string, unknown>;
}

interface TurnPayload {
  action: string;
  siteId: string | null;
  message: string;
  sessionId?: string;
  form?: Record<string, string | undefined>;
  params?: Record<string, string>;
  history?: { role: "user" | "assistant"; text: string }[];
  model?: string;
}

interface SiteSummaryEvent {
  event: "summary:start" | "summary:done";
  data: { siteId: string; ok?: boolean; skipped?: boolean; summary?: string; error?: string };
}

type PermissionDecision = "allow" | "always" | "full" | "deny";

interface TurnFile {
  name: string;
  type: string;
  data: string;
}

export interface AgentBridge {
  runTurn: (
    payload: TurnPayload & { files?: TurnFile[] },
  ) => Promise<{ turnId?: string; error?: string }>;
  onEvent: (cb: (m: AgentEvent) => void) => () => void;
  abort: (turnId: string) => void;
  describeSite: (siteId: string) => Promise<{ started?: boolean; error?: string }>;
  onSiteSummaryEvent: (cb: (m: SiteSummaryEvent) => void) => () => void;
  onBillingBlocked: (cb: (m: { message: string }) => void) => () => void;
  respondPermission: (
    requestId: string,
    decision: PermissionDecision,
  ) => Promise<{ ok?: boolean; error?: string }>;
}

const RUNNER = "/api/v1/agent/runner";

const turnListeners = new Set<(m: AgentEvent) => void>();
const summaryListeners = new Set<(m: SiteSummaryEvent) => void>();
const billingListeners = new Set<(m: { message: string }) => void>();
const turnAborts = new Map<string, AbortController>();
let events: EventSource | null = null;

function emitTurn(m: AgentEvent) {
  for (const l of turnListeners) l(m);
}

function blocked(message: string) {
  setBillingBlock({ code: "insufficient_credits", message });
  for (const l of billingListeners) l({ message });
}

function userEventsWanted(): boolean {
  return summaryListeners.size + billingListeners.size > 0;
}

function openUserEvents() {
  if (events || typeof window === "undefined" || typeof EventSource === "undefined") return;
  events = new EventSource(`${RUNNER}/events`);
  events.onmessage = (e) => {
    let m: { event?: string; data?: Record<string, unknown> };
    try {
      m = JSON.parse(e.data);
    } catch {
      return;
    }
    const data = m.data ?? {};
    if (m.event === "summary:start" || m.event === "summary:done") {
      const event = { event: m.event, data } as SiteSummaryEvent;
      for (const l of summaryListeners) l(event);
    } else if (m.event === "billing:blocked") {
      blocked(typeof data.message === "string" ? data.message : "Out of credits.");
    }
  };
}

function closeUserEventsIfIdle() {
  if (userEventsWanted() || !events) return;
  events.close();
  events = null;
}

function subscribeUser<T>(set: Set<T>, cb: T): () => void {
  set.add(cb);
  openUserEvents();
  return () => {
    set.delete(cb);
    closeUserEventsIfIdle();
  };
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method: "POST",
    headers: { ...siteHeader(), "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message = payload?.error?.message ?? `Request failed (${res.status})`;
    if (res.status === 402) blocked(message);
    throw new Error(message);
  }
  return payload.data as T;
}

function frames(buffer: string): { frames: string[]; rest: string } {
  const parts = buffer.split(/\r?\n\r?\n/);
  const rest = parts.pop() ?? "";
  const out: string[] = [];
  for (const part of parts) {
    const data = part
      .split(/\r?\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart())
      .join("\n");
    if (data) out.push(data);
  }
  return { frames: out, rest };
}

async function pumpTurn(
  res: Response,
  onTurnId: (id: string) => void,
): Promise<void> {
  const reader = res.body?.getReader();
  if (!reader) throw new Error("The agent sent no stream.");
  const decoder = new TextDecoder();
  let buffer = "";
  let turnId: string | null = null;
  let finished = false;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parsed = frames(buffer);
      buffer = parsed.rest;
      for (const raw of parsed.frames) {
        let m: AgentEvent;
        try {
          m = JSON.parse(raw) as AgentEvent;
        } catch {
          continue;
        }
        if (m.event === "turn") {
          turnId = m.turnId;
          onTurnId(m.turnId);
          continue;
        }
        if (m.event === "done") {
          finished = true;
          const error = m.data?.error;
          if (!m.data?.ok && typeof error === "string" && /credit|billing|402/i.test(error)) {
            blocked(error);
          }
        }
        emitTurn(m);
      }
    }
  } catch (e) {
    if (turnId && !finished) {
      const aborted = turnAborts.get(turnId)?.signal.aborted;
      emitTurn({
        turnId,
        event: "done",
        data: {
          ok: false,
          costUsd: 0,
          error: aborted ? null : e instanceof Error ? e.message : "The agent stream broke.",
        },
      });
      finished = true;
    }
  } finally {
    if (turnId) {
      turnAborts.delete(turnId);
      if (!finished) {
        emitTurn({
          turnId,
          event: "done",
          data: { ok: false, costUsd: 0, error: "The agent stream ended early." },
        });
      }
    }
  }
}

const webBridge: AgentBridge = {
  runTurn: (payload) =>
    new Promise((resolve) => {
      const controller = new AbortController();
      let answered = false;
      const answer = (r: { turnId?: string; error?: string }) => {
        if (answered) return;
        answered = true;
        resolve(r);
      };
      fetch(`${RUNNER}/turns`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(payload.siteId ? { "x-meelu-site": payload.siteId } : {}),
        },
        body: JSON.stringify(payload),
        signal: controller.signal,
      })
        .then(async (res) => {
          if (!res.ok) {
            const body = await res.json().catch(() => ({}));
            const message = body?.error?.message ?? `The agent could not start (${res.status}).`;
            if (res.status === 402) {
              const block = readBillingBlock(body?.error);
              if (block) setBillingBlock(block);
              blocked(message);
            }
            answer({ error: message });
            return;
          }
          await pumpTurn(res, (id) => {
            turnAborts.set(id, controller);
            answer({ turnId: id });
          });
          answer({ error: "The agent closed the stream before the task started." });
        })
        .catch((e: unknown) => {
          answer({ error: e instanceof Error ? e.message : "The agent could not start." });
        });
    }),
  onEvent: (cb) => {
    turnListeners.add(cb);
    return () => {
      turnListeners.delete(cb);
    };
  },
  abort: (turnId) => {
    void post(`${RUNNER}/turns/${encodeURIComponent(turnId)}/abort`).catch(() => {});
    turnAborts.get(turnId)?.abort();
  },
  describeSite: async (siteId) => {
    try {
      return await post<{ started: boolean }>(
        `${RUNNER}/sites/${encodeURIComponent(siteId)}/describe`,
      );
    } catch (e) {
      return { error: e instanceof Error ? e.message : "Could not describe the site." };
    }
  },
  onSiteSummaryEvent: (cb) => subscribeUser(summaryListeners, cb),
  onBillingBlocked: (cb) => subscribeUser(billingListeners, cb),
  respondPermission: async (requestId, decision) => {
    try {
      return await post<{ ok: boolean }>(
        `${RUNNER}/permissions/${encodeURIComponent(requestId)}`,
        { decision },
      );
    } catch (e) {
      return { error: e instanceof Error ? e.message : "Could not answer." };
    }
  },
};

export function bridge(): AgentBridge | null {
  if (typeof window === "undefined") return null;
  return webBridge;
}

interface TurnResult {
  ok: boolean;
  text: string;
  sessionId: string | null;
  error?: string;
}

export interface StreamOptions extends Omit<TurnPayload, "siteId"> {
  siteId?: string | null;
  onText?: (chunk: string, full: string) => void;
  onTool?: (name: string) => void;
  onEvent?: (e: AgentEvent) => void;
}

export interface RunningTurn {
  result: Promise<TurnResult>;
  abort: () => void;
}

export function streamTurn(opts: StreamOptions): RunningTurn {
  const b = bridge();
  if (!b) {
    return {
      abort: () => {},
      result: Promise.resolve({
        ok: false,
        text: "",
        sessionId: null,
        error: "The agent is not available here.",
      }),
    };
  }

  const siteId = opts.siteId === undefined ? currentSiteId() : opts.siteId;
  let turnId: string | null = null;
  let raw = "";
  let sessionId: string | null = opts.sessionId ?? null;
  let failure: string | null = null;
  let aborted = false;
  const pending: AgentEvent[] = [];

  let finish: (r: TurnResult) => void = () => {};
  const result = new Promise<TurnResult>((resolve) => {
    finish = resolve;
  });

  const settle = () => {
    off();
    finish({
      ok: !failure,
      text: raw.trim(),
      sessionId,
      error: failure ?? undefined,
    });
  };

  const handle = (m: AgentEvent) => {
    opts.onEvent?.(m);
    if (m.event === "session" && typeof m.data.sessionId === "string") {
      sessionId = m.data.sessionId;
    } else if (m.event === "text" && typeof m.data.text === "string") {
      raw += m.data.text;
      opts.onText?.(m.data.text, raw);
    } else if (m.event === "tool" && typeof m.data.name === "string") {
      opts.onTool?.(m.data.name);
    } else if (m.event === "done") {
      if (!m.data.ok && typeof m.data.error === "string") failure = m.data.error;
      settle();
    }
  };

  const off = b.onEvent((m) => {
    if (turnId === null) {
      pending.push(m);
      return;
    }
    if (m.turnId !== turnId) return;
    handle(m);
  });

  const start = b.runTurn({
    action: opts.action,
    siteId,
    message: opts.message,
    sessionId: opts.sessionId,
    form: opts.form ?? {},
    params: opts.params,
    history: opts.history,
    model: taskModel() ?? undefined,
  });

  void start
    .then((res) => {
      if (aborted) return;
      if (res.error || !res.turnId) {
        failure = res.error ?? "The agent could not start the task.";
        settle();
        return;
      }
      turnId = res.turnId;
      const queued = pending.splice(0, pending.length);
      for (const m of queued) if (m.turnId === turnId) handle(m);
    })
    .catch((e: unknown) => {
      failure = e instanceof Error ? e.message : String(e);
      settle();
    });

  return {
    result,
    abort: () => {
      aborted = true;
      if (turnId) b.abort(turnId);
      settle();
    },
  };
}

export function usePinnedSite(): string | null {
  const [siteId] = useState<string | null>(() => currentSiteId());
  return siteId;
}
