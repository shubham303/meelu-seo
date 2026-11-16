"use client";

import { useEffect, useMemo, useState } from "react";
import { Bot, Check, ChevronRight, CircleAlert, Clock, Sparkles } from "lucide-react";
import { AgentChat, type AgentChatItem } from "@/components/agent/agent-chat";
import { stepLine, toolLabel } from "@/components/agent/tool-labels";
import {
  isActiveRun,
  isWaitingRun,
  skipSentence,
  useSiteDesks,
  waitingSentence,
  type AgentRun,
  type AgentRunEvent,
  type AgentRunEventsPage,
} from "@/components/agents";
import { DESK_LABEL, type DeskId } from "@/components/desks";
import { Button } from "@/components/ui";
import { api } from "@/lib/use-api";
import { StopRunButton } from "@/features/agent-runs/stop-run";
import { cn, formatRelative } from "@/lib/utils";
import { SidePanel } from "./side-panel";

const POLL_MS = 1500;
const WAITING_POLL_MS = 15000;
const RETRY_MS = 5000;
const PAGE = 500;

export interface RunViewSource {
  eventsPath: (runId: string) => string;
  stopPath: (runId: string) => string;
  agentOf?: (agentKey: string) => { name: string; desk: DeskId | null } | undefined;
  context?: string;
  canAsk: boolean;
}

export const SITE_RUN_SOURCE: RunViewSource = {
  eventsPath: (runId) => `/api/v1/site/agent-runs/${encodeURIComponent(runId)}/events`,
  stopPath: (runId) => `/api/v1/site/agent-runs/${encodeURIComponent(runId)}/stop`,
  canAsk: true,
};

export interface RunAskInit {
  agentName: string;
  desk: DeskId | null;
  summary: string;
  finishedAt: string | null;
}

function useRunFeed(eventsPath: string) {
  const [run, setRun] = useState<AgentRun | null>(null);
  const [events, setEvents] = useState<AgentRunEvent[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let after = 0;

    const tick = async () => {
      try {
        const page = await api<AgentRunEventsPage>(`${eventsPath}?after=${after}&limit=${PAGE}`);
        if (cancelled) return;
        const fresh = page.events.filter((e) => e.seq > after);
        if (fresh.length > 0) {
          after = fresh[fresh.length - 1].seq;
          setEvents((prev) => [...prev, ...fresh]);
        }
        setRun(page.run);
        setError(null);
        if (page.hasMore) timer = setTimeout(tick, 0);
        else if (isActiveRun(page.run)) timer = setTimeout(tick, POLL_MS);
        else if (isWaitingRun(page.run)) timer = setTimeout(tick, WAITING_POLL_MS);
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : "Meelu could not load this run.");
        timer = setTimeout(tick, RETRY_MS);
      }
    };
    void tick();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [eventsPath]);

  return { run, events, error, setRun };
}

interface ToolStep {
  id: string;
  name: string;
  input: string;
  result?: { text: string; error: boolean };
  saved: boolean;
}

type FeedItem =
  | { kind: "brief"; key: number; text: string }
  | { kind: "text"; key: number; text: string }
  | { kind: "tool"; key: number; step: ToolStep }
  | { kind: "note"; key: number; text: string };

function feedOf(events: AgentRunEvent[]): FeedItem[] {
  const items: FeedItem[] = [];
  const tools = new Map<string, ToolStep>();
  const lastByName = new Map<string, ToolStep>();
  for (const e of events) {
    const text = typeof e.data.text === "string" ? e.data.text : "";
    if (e.kind === "brief") items.push({ kind: "brief", key: e.seq, text });
    else if (e.kind === "note") items.push({ kind: "note", key: e.seq, text });
    else if (e.kind === "text") {
      const last = items[items.length - 1];
      if (last?.kind === "text") last.text += text;
      else items.push({ kind: "text", key: e.seq, text });
    } else if (e.kind === "tool") {
      const step: ToolStep = {
        id: String(e.data.id ?? e.seq),
        name: String(e.data.name ?? ""),
        input: typeof e.data.input === "string" ? e.data.input : "",
        saved: false,
      };
      tools.set(step.id, step);
      lastByName.set(step.name, step);
      items.push({ kind: "tool", key: e.seq, step });
    } else if (e.kind === "result") {
      const step = tools.get(String(e.data.id ?? ""));
      if (step) step.result = { text, error: e.data.error === true };
    } else if (e.kind === "wrote") {
      const step = lastByName.get(String(e.data.tool ?? ""));
      if (step) step.saved = true;
    }
  }
  return items.filter((it) => it.kind !== "text" || it.text.trim().length > 0);
}

function ToolCard({ step, live }: { step: ToolStep; live: boolean }) {
  const label = toolLabel(step.name);
  const waiting = live && !step.result;
  return (
    <details className="group rounded-lg border border-edge bg-panel2/50 text-sm">
      <summary className="flex cursor-pointer list-none items-center gap-2 px-3 py-2 text-sub [&::-webkit-details-marker]:hidden">
        <ChevronRight size={13} className="shrink-0 text-faint transition-transform group-open:rotate-90" aria-hidden />
        {waiting ? (
          <span className="h-3 w-3 shrink-0 animate-spin rounded-full border-2 border-[#c7d2fe] border-t-accent" aria-hidden />
        ) : step.result?.error ? (
          <CircleAlert size={13} className="shrink-0 text-bad" aria-hidden />
        ) : (
          <Check size={13} className={cn("shrink-0", step.saved ? "text-good" : "text-faint")} aria-hidden />
        )}
        <span className={cn("min-w-0 flex-1 truncate", step.saved && "font-medium text-ink")}>
          {waiting ? label.doing : label.done}
        </span>
        {step.result?.error && <span className="shrink-0 text-xs text-bad">This step did not work</span>}
      </summary>
      <div className="space-y-2 border-t border-edge px-3 py-2.5">
        {step.input ? (
          <div>
            <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-faint">What it asked for</p>
            <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words rounded-md bg-panel px-2.5 py-2 font-mono text-[11px] leading-relaxed text-sub">
              {step.input}
            </pre>
          </div>
        ) : null}
        <div>
          <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-faint">What came back</p>
          {step.result ? (
            <pre className="max-h-72 overflow-auto whitespace-pre-wrap break-words rounded-md bg-panel px-2.5 py-2 font-mono text-[11px] leading-relaxed text-sub">
              {step.result.text || "Nothing came back."}
            </pre>
          ) : (
            <p className="text-xs text-faint">{live ? "Meelu is still waiting for the answer." : "Nothing came back."}</p>
          )}
        </div>
      </div>
    </details>
  );
}

function BriefCard({ text }: { text: string }) {
  return (
    <details className="group rounded-lg border border-accent/30 bg-accent-soft/60 text-sm">
      <summary className="flex cursor-pointer list-none items-center gap-2 px-3 py-2 font-medium text-accent [&::-webkit-details-marker]:hidden">
        <ChevronRight size={13} className="shrink-0 transition-transform group-open:rotate-90" aria-hidden />
        What the check found before the agent started
      </summary>
      <pre className="max-h-80 overflow-auto whitespace-pre-wrap break-words border-t border-accent/20 px-3 py-2.5 font-sans text-xs leading-relaxed text-sub">
        {text}
      </pre>
    </details>
  );
}

function statusLine(run: AgentRun | null): string {
  if (!run) return "Loading the run…";
  if (run.status === "running") return `Working now · started ${formatRelative(run.startedAt ?? run.createdAt)}`;
  if (run.status === "queued") return `Up next · queued ${formatRelative(run.createdAt)}`;
  const at = formatRelative(run.finishedAt ?? run.createdAt);
  if (run.status === "waiting") return `Waiting since ${at}`;
  if (run.status === "done") return `Finished ${at}`;
  if (run.status === "skipped") return `Skipped ${at}`;
  if (run.status === "stopped") return `Stopped by you ${at}`;
  return `Stopped with an error ${at}`;
}

export function AgentRunView({
  runId,
  open,
  width,
  onWidthChange,
  maximized,
  onMaximizedChange,
  onOpenChange,
  onAsk,
  source = SITE_RUN_SOURCE,
}: {
  runId: string;
  open: boolean;
  width: number;
  onWidthChange: (width: number) => void;
  maximized: boolean;
  onMaximizedChange: (maximized: boolean) => void;
  onOpenChange: (open: boolean) => void;
  onAsk?: (init: RunAskInit) => void;
  source?: RunViewSource;
}) {
  const { run, events, error, setRun } = useRunFeed(source.eventsPath(runId));
  const { agents } = useSiteDesks();
  const agent = run ? (source.agentOf?.(run.agentKey) ?? agents.get(run.agentKey)) : undefined;
  const name = agent?.name ?? (run ? run.agentKey.replace(/[-_]+/g, " ") : "Agent run");
  const desk = agent?.desk ?? null;
  const live = run?.status === "running";
  const feed = useMemo(() => feedOf(events), [events]);

  const items: AgentChatItem[] = feed.map((it) => {
    if (it.kind === "text") return { kind: "assistant", key: it.key, text: it.text };
    if (it.kind === "brief") return { kind: "custom", key: it.key, render: <BriefCard text={it.text} /> };
    if (it.kind === "note") {
      return { kind: "custom", key: it.key, render: <p className="text-xs text-faint">{it.text}</p> };
    }
    return { kind: "custom", key: it.key, render: <ToolCard step={it.step} live={live} /> };
  });

  const emptyState = !run ? null : run.status === "queued" ? (
    <p className="text-sm text-faint">Nothing has happened yet, because this agent is still waiting for its turn.</p>
  ) : run.status === "waiting" ? (
    <p className="text-sm text-faint">Nothing has happened yet, because this agent cannot start until it has what it needs.</p>
  ) : run.status === "stopped" ? (
    <p className="text-sm text-faint">You stopped this run before the agent did anything.</p>
  ) : run.status === "done" ? (
    <p className="text-sm text-faint">This agent ran a quick check that did not need a conversation, so its summary below is all there is to see.</p>
  ) : run.status === "running" ? null : (
    <p className="text-sm text-faint">This run has no conversation to show.</p>
  );

  const footer = !run ? (
    <p className="text-xs text-faint">{error ?? "Loading the run…"}</p>
  ) : run.status === "queued" || run.status === "running" ? (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-sub">
          This agent works on its own, so you can watch it here but you cannot reply to it.
        </p>
        <StopRunButton path={source.stopPath(runId)} onStopped={setRun} />
      </div>
      {error && <p className="text-xs text-bad">{error}</p>}
    </div>
  ) : run.status === "done" ? (
    <div className="space-y-3 rounded-xl border border-edge bg-panel2/50 px-4 py-3">
      <p className="flex items-start gap-2 text-sm text-ink">
        <Check size={15} className="mt-0.5 shrink-0 text-good" aria-hidden />
        <span>{run.summary || "The agent finished without a summary."}</span>
      </p>
      {source.canAsk && onAsk && desk && run.summary && (
        <Button
          size="sm"
          variant="outline"
          onClick={() =>
            onAsk({ agentName: name, desk, summary: run.summary ?? "", finishedAt: run.finishedAt ?? null })
          }
        >
          <Sparkles size={13} className="mr-1.5" aria-hidden />
          Ask Meelu about this
        </Button>
      )}
    </div>
  ) : run.status === "waiting" ? (
    <div className="flex flex-wrap items-start justify-between gap-2">
      <p className="flex items-start gap-2 text-sm text-sub">
        <Clock size={15} className="mt-0.5 shrink-0 text-warn" aria-hidden />
        <span>{waitingSentence(run.skipReason)}</span>
      </p>
      <StopRunButton path={source.stopPath(runId)} onStopped={setRun} />
    </div>
  ) : run.status === "skipped" ? (
    <p className="text-sm text-sub">{skipSentence(run.skipReason)}</p>
  ) : run.status === "stopped" ? (
    <p className="text-sm text-sub">You stopped this run, so the agent did not finish it.</p>
  ) : (
    <p className="flex items-start gap-2 text-sm text-bad">
      <CircleAlert size={15} className="mt-0.5 shrink-0" aria-hidden />
      <span>The run stopped with an error: {run.error || "Meelu did not get a reason."}</span>
    </p>
  );

  return (
    <SidePanel
      open={open}
      width={width}
      onWidthChange={onWidthChange}
      maximized={maximized}
      onMaximizedChange={onMaximizedChange}
      onOpenChange={onOpenChange}
      icon={<Bot size={16} className="shrink-0 text-accent" aria-hidden />}
      title={name}
      subtitle={`${source.context ? `${source.context} · ` : ""}${desk ? `${DESK_LABEL[desk]} desk · ` : ""}${statusLine(run)}`}
      closeLabel="Close agent run"
    >
      <AgentChat
        className="flex-1 min-h-0 px-5 py-4"
        items={items}
        busy={live}
        thinkingLabel={stepLine(run?.step)}
        emptyState={emptyState}
        onSend={() => {}}
        footer={footer}
      />
    </SidePanel>
  );
}
