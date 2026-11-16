"use client";

import { useMemo, useState } from "react";
import type { DeskId } from "@/components/desks";
import { Input } from "@/components/ui";
import { DESK_ORDER } from "@/features/desks/desk-info";
import { RunHistory, type RunHistoryAgent } from "@/features/agent-runs/run-history";
import { useApi } from "@/lib/use-api";
import { AgentRunView, type RunViewSource } from "../../agent-run-view";
import { SHEET_DEFAULT } from "../../side-panel";
import { AdminPage, RunNowForm, type AdminAgent, type AdminRun } from "../admin-shared";

function tokens(run: AdminRun): string | null {
  const total = run.tokensIn + run.tokensOut;
  return total > 0 ? `${total.toLocaleString("en-US")} tokens` : null;
}

export default function AdminRunsPage() {
  const definitions = useApi<AdminAgent[]>("/api/v1/admin/agents");
  const [search, setSearch] = useState("");
  const [opened, setOpened] = useState<AdminRun | null>(null);
  const [open, setOpen] = useState(false);
  const [width, setWidth] = useState(SHEET_DEFAULT);
  const [maximized, setMaximized] = useState(false);
  const [queued, setQueued] = useState(0);

  const agents = useMemo(() => {
    const byKey = new Map<string, RunHistoryAgent>();
    for (const a of definitions.data ?? []) byKey.set(a.key, { key: a.key, name: a.name, desk: a.desk as DeskId });
    return byKey;
  }, [definitions.data]);
  const desks = useMemo(() => DESK_ORDER.filter((d) => [...agents.values()].some((a) => a.desk === d)), [agents]);
  const runnable = useMemo(
    () => [...agents.values()].sort((a, b) => a.name.localeCompare(b.name)),
    [agents],
  );

  const query = search.trim();
  const scope = query ? new URLSearchParams({ q: query }).toString() : "";

  const source: RunViewSource | null = opened
    ? {
        eventsPath: (runId) => `/api/v1/admin/runs/${encodeURIComponent(runId)}/events`,
        stopPath: (runId) => `/api/v1/admin/runs/${encodeURIComponent(runId)}/stop`,
        agentOf: (key) => agents.get(key),
        context: `${opened.domain} · ${opened.email}`,
        canAsk: false,
      }
    : null;

  return (
    <AdminPage
      title="Agent runs"
      subtitle="Every agent run for every user and every website, newest first. Open a run to read what the agent looked at and what it found."
    >
      <section className="flex flex-col gap-2 rounded-2xl border border-edge bg-panel p-4">
        <div className="text-xs font-bold uppercase tracking-wide text-faint">Run an agent now on any site</div>
        <RunNowForm agents={runnable} onQueued={() => setQueued((n) => n + 1)} />
      </section>

      <RunHistory<AdminRun>
        listPath="/api/v1/admin/runs"
        summaryPath="/api/v1/admin/runs/summary"
        scope={scope}
        agents={agents}
        desks={desks}
        refreshKey={queued}
        onOpen={(run) => {
          setOpened(run);
          setOpen(true);
        }}
        rowDetail={(run) => [run.domain, run.email, tokens(run)].filter(Boolean).join(" · ")}
        toolbar={
          <Input
            type="search"
            aria-label="Search runs by user email or website"
            placeholder="Search by user email or website domain"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="max-w-md"
          />
        }
        emptyTitle="No agent has run yet"
        emptyHint="Every agent run for every user will show up here once the agents start working."
      />

      {opened && source && (
        <AgentRunView
          key={opened.id}
          runId={opened.id}
          open={open}
          width={width}
          onWidthChange={setWidth}
          maximized={maximized}
          onMaximizedChange={setMaximized}
          onOpenChange={setOpen}
          source={source}
        />
      )}
    </AdminPage>
  );
}
