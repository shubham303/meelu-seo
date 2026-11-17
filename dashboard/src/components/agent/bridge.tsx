"use client";

import { useState } from "react";
import { currentSiteId, siteHeader } from "@/lib/current-site";
import { showPaywall } from "@/features/plan/paywall-signal";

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
}

type PermissionDecision = "allow" | "always" | "full" | "deny";

interface TurnFile {
  name: string;
  type: string;
  data: string;
}

interface AgentBridge {
  runTurn: (
    payload: TurnPayload & { files?: TurnFile[] },
  ) => Promise<{ turnId?: string; error?: string; code?: string }>;
  onEvent: (cb: (m: AgentEvent) => void) => () => void;
  abort: (turnId: string) => void;
  describeSite: (siteId: string) => Promise<{ started?: boolean; error?: string }>;
  respondPermission: (
    requestId: string,
    decision: PermissionDecision,
  ) => Promise<{ ok?: boolean; error?: string }>;
}

const RUNNER = "/api/v1/agent/runner";

const turnListeners = new Set<(m: AgentEvent) => void>();
const turnAborts = new Map<string, AbortController>();

function emitTurn(m: AgentEvent) {
  for (const l of turnListeners) l(m);
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method: "POST",
    headers: { ...siteHeader(), "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 402) showPaywall();
    const message = payload?.error?.message ?? `Request failed (${res.status})`;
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
        if (m.event === "done") finished = true;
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
      const answer = (r: { turnId?: string; error?: string; code?: string }) => {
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
            if (res.status === 402) showPaywall();
            const body = await res.json().catch(() => ({}));
            const message = body?.error?.message ?? `The agent could not start (${res.status}).`;
            answer({ error: message, code: typeof body?.error?.code === "string" ? body.error.code : undefined });
            return;
          }
          await pumpTurn(res, (id) => {
            turnAborts.set(id, controller);
            answer({ turnId: id });
          });
          answer({ error: "The agent stopped before the task started." });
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
  error?: string;
}

interface StreamOptions {
  action: string;
  siteId: string | null;
  message: string;
  onText?: (chunk: string, full: string) => void;
  onTool?: (name: string) => void;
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
        error: "The agent is not available here.",
      }),
    };
  }

  let turnId: string | null = null;
  let raw = "";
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
      error: failure ?? undefined,
    });
  };

  const handle = (m: AgentEvent) => {
    if (m.event === "text" && typeof m.data.text === "string") {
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
    siteId: opts.siteId,
    message: opts.message,
    form: {},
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
