"use client";

import { useMemo, useState } from "react";
import { DESK_LABEL, type DeskId } from "@/components/desks";
import { NEED_LABEL, type AgentNeed } from "@/components/agents";
import { Button, Select, Spinner, Switch, Textarea } from "@/components/ui";
import { DESK_ORDER, everyText } from "@/features/desks/desk-info";
import { api, useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import {
  AdminPage,
  Pill,
  RunNowForm,
  Stat,
  StatRow,
  TD,
  TH,
  percent,
  useOffsetPage,
  type AdminAgent,
  type AdminRun,
} from "./admin-shared";

const EVERY_CHOICES = [1, 2, 3, 7, 14, 30, 90];

const DESK_CHIP: Record<string, string> = {
  seo: "bg-accent-soft text-accent-hi",
  "technical-seo": "bg-bad/10 text-bad",
  "internal-links": "bg-good/10 text-good",
  analytics: "bg-[#f0f9ff] text-[#0369a1]",
  backlinks: "bg-warn/10 text-warn",
  geo: "bg-[#f5f3ff] text-[#6d28d9]",
  "local-seo": "bg-[#ecfeff] text-[#0e7490]",
};

function deskName(desk: string): string {
  return DESK_LABEL[desk as DeskId] ?? desk;
}

function DeskChip({ desk }: { desk: string }) {
  return (
    <span className={cn("rounded-full px-2.5 text-xs font-semibold leading-5 whitespace-nowrap", DESK_CHIP[desk] ?? "bg-panel2 text-sub")}>
      {deskName(desk)}
    </span>
  );
}

function rateLabel(a: AdminAgent): string {
  return a.desk === "analytics" ? "Marked useful" : "Approved";
}

function AgentPanel({ agent, onSaved }: { agent: AdminAgent; onSaved: (a: AdminAgent) => void }) {
  const [prompt, setPrompt] = useState(agent.prompt);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const words = prompt.trim() ? prompt.trim().split(/\s+/).length : 0;
  const changed = prompt !== agent.prompt;

  async function patch(body: Partial<Pick<AdminAgent, "enabled" | "everyDays" | "prompt">>, done: string) {
    setSaving(true);
    setMessage(null);
    try {
      const updated = await api<AdminAgent>(`/api/v1/admin/agents/${agent.key}`, { method: "PATCH", body });
      onSaved(updated);
      setMessage({ ok: true, text: done });
    } catch (e) {
      setMessage({ ok: false, text: e instanceof Error ? e.message : "Could not save." });
    } finally {
      setSaving(false);
    }
  }

  return (
    <aside className="sticky top-4 flex min-w-0 flex-[2_1_420px] flex-col gap-4 rounded-2xl border border-edge bg-panel p-5">
      <div className="flex items-start justify-between gap-2.5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-display text-xl font-bold text-ink">{agent.name}</h2>
            <DeskChip desk={agent.desk} />
          </div>
          <div className="mt-0.5 text-[13px] text-sub">{agent.job}</div>
        </div>
        <span className="rounded-full bg-panel2 px-2.5 text-xs font-semibold leading-5 text-[#334155]">v{agent.version}</span>
      </div>

      <div>
        <div className="mb-1.5 text-xs font-bold uppercase tracking-wide text-faint">Parent desk</div>
        <div className="text-[13px] text-[#334155]">
          It runs on every site whose owner turned on the {deskName(agent.desk)} desk, which is {agent.sitesOn}{" "}
          {agent.sitesOn === 1 ? "site" : "sites"} right now.
          {agent.needs.length > 0 &&
            ` It needs ${agent.needs.map((n) => NEED_LABEL[n as AgentNeed] ?? n).join(" and ")}, and without it the run waits and starts as soon as it is there.`}
        </div>
      </div>

      <div>
        <div className="mb-1.5 text-xs font-bold uppercase tracking-wide text-faint">Schedule</div>
        <label className="flex flex-wrap items-center gap-2 text-[13px] text-sub">
          Runs every
          <span className="w-32">
            <Select
              aria-label="Runs every"
              value={String(agent.everyDays)}
              disabled={saving}
              onChange={(e) => void patch({ everyDays: Number(e.target.value) }, "Schedule saved.")}
            >
              {[...new Set([...EVERY_CHOICES, agent.everyDays])]
                .sort((a, b) => a - b)
                .map((d) => (
                  <option key={d} value={d}>
                    {d === 1 ? "1 day" : `${d} days`}
                  </option>
                ))}
            </Select>
          </span>
          on each site
        </label>
        <div className="mt-1.5 text-xs text-faint">
          Every site uses the same prompt and settings, but each site gets its own run on its own schedule.
        </div>
      </div>

      <div>
        <div className="mb-1.5 text-xs font-bold uppercase tracking-wide text-faint">1 · The check (no model, runs first)</div>
        <div className="rounded-[10px] border border-edge bg-bg p-3 font-mono text-[13px] text-[#334155]">{agent.check}</div>
        <div className="mt-1.5 text-xs text-faint">
          When the check finds nothing new since the last run, Meelu saves the run as <b>skipped</b> and the model
          does not run. When the check finds that something the agent needs is missing, the run is <b>waiting</b>{" "}
          and starts as soon as it is there.
        </div>
      </div>

      <div>
        <div className="mb-1.5 flex items-baseline justify-between">
          <div className="text-xs font-bold uppercase tracking-wide text-faint">2 · The prompt</div>
          <span className="text-xs text-faint">{words} words</span>
        </div>
        {agent.prompt === "" && !changed ? (
          <div className="rounded-[10px] border border-edge bg-bg p-3 text-[13px] text-sub">
            This agent does not use a model.
          </div>
        ) : (
          <Textarea rows={11} aria-label="Agent prompt" value={prompt} onChange={(e) => setPrompt(e.target.value)} />
        )}
      </div>

      <div>
        <div className="mb-1.5 text-xs font-bold uppercase tracking-wide text-faint">Last 7 days, all sites</div>
        <div className="grid grid-cols-3 gap-2">
          <div className="rounded-[10px] bg-bg p-2.5">
            <div className="text-xs text-faint">Model ran</div>
            <div className="font-bold text-ink">
              {agent.modelRuns} of {agent.runs}
            </div>
          </div>
          <div className="rounded-[10px] bg-bg p-2.5">
            <div className="text-xs text-faint">Waiting · skipped · failed</div>
            <div className="font-bold text-ink">
              {agent.waiting} · {agent.skipped} · <span className={agent.failed ? "text-bad" : ""}>{agent.failed}</span>
            </div>
          </div>
          <div className="rounded-[10px] bg-bg p-2.5">
            <div className="text-xs text-faint">{rateLabel(agent)}</div>
            <div className="font-bold text-ink">{percent(agent.approvalRate)}</div>
          </div>
        </div>
      </div>

      {message && <p className={cn("text-sm", message.ok ? "text-good" : "text-bad")}>{message.text}</p>}

      <div className="flex flex-wrap items-center gap-2 border-t border-edge pt-3.5">
        <Button
          disabled={saving || !changed}
          onClick={() => void patch({ prompt }, `Saved as v${agent.version + 1}.`)}
        >
          Save as v{agent.version + 1}
        </Button>
        {changed && (
          <Button variant="ghost" onClick={() => setPrompt(agent.prompt)}>
            Undo changes
          </Button>
        )}
      </div>

      <div className="flex flex-col gap-1.5 border-t border-edge pt-3.5">
        <div className="text-xs font-bold uppercase tracking-wide text-faint">Run it now on any site</div>
        <RunNowForm agents={[{ key: agent.key, name: agent.name }]} />
      </div>
    </aside>
  );
}

function AgentsTab({
  agents,
  onChange,
}: {
  agents: AdminAgent[];
  onChange: (a: AdminAgent) => void;
}) {
  const [desk, setDesk] = useState<string>("all");
  const [selected, setSelected] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const desks = DESK_ORDER.filter((d) => agents.some((a) => a.desk === d));
  const shown = agents
    .filter((a) => desk === "all" || a.desk === desk)
    .sort((a, b) => DESK_ORDER.indexOf(a.desk as DeskId) - DESK_ORDER.indexOf(b.desk as DeskId));
  const current = agents.find((a) => a.key === selected) ?? shown[0] ?? null;

  const toggle = async (a: AdminAgent, enabled: boolean) => {
    setError(null);
    try {
      onChange(await api<AdminAgent>(`/api/v1/admin/agents/${a.key}`, { method: "PATCH", body: { enabled } }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not change the agent.");
    }
  };

  return (
    <div className="flex flex-wrap items-start gap-[18px]">
      <section className="min-w-0 flex-[3_1_640px] rounded-2xl border border-edge bg-panel px-1.5 pb-0.5 pt-1.5">
        <div className="flex flex-wrap gap-2 p-2.5">
          <Pill active={desk === "all"} onClick={() => setDesk("all")}>
            All
          </Pill>
          {desks.map((d) => (
            <Pill key={d} active={desk === d} onClick={() => setDesk(d)}>
              {deskName(d)}
            </Pill>
          ))}
        </div>
        {error && <p className="px-3 pb-2 text-sm text-bad">{error}</p>}
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <thead>
              <tr className="border-b border-edge">
                <th className={TH}>On</th>
                <th className={TH}>Agent</th>
                <th className={TH}>Parent desk</th>
                <th className={TH}>Runs every</th>
                <th className={cn(TH, "text-right")}>Runs 7d</th>
                <th className={cn(TH, "text-right")}>Model ran</th>
                <th className={cn(TH, "text-right")}>Approved / useful</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((a) => (
                <tr
                  key={a.key}
                  onClick={() => setSelected(a.key)}
                  className={cn(
                    "cursor-pointer border-b border-panel2 hover:bg-bg",
                    current?.key === a.key && "bg-accent-soft hover:bg-accent-soft",
                  )}
                >
                  <td className={TD}>
                    <Switch on={a.enabled} label={`Turn ${a.name} on or off`} onChange={(on) => void toggle(a, on)} />
                  </td>
                  <td className={TD}>
                    <div className={cn("font-semibold text-ink", !a.enabled && "opacity-45")}>{a.name}</div>
                    <div className="text-xs text-faint">{a.job}</div>
                  </td>
                  <td className={TD}>
                    <DeskChip desk={a.desk} />
                  </td>
                  <td className={cn(TD, "whitespace-nowrap")}>{everyText(a.everyDays)}</td>
                  <td className={cn(TD, "text-right tabular-nums")}>{a.runs}</td>
                  <td className={cn(TD, "text-right tabular-nums")}>{a.modelRuns}</td>
                  <td className={cn(TD, "text-right font-semibold tabular-nums")}>{percent(a.approvalRate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {current && <AgentPanel key={`${current.key}:${current.version}`} agent={current} onSaved={onChange} />}
    </div>
  );
}

export default function AdminAgentsPage() {
  const agents = useApi<AdminAgent[]>("/api/v1/admin/agents");
  const running = useOffsetPage<AdminRun>("/api/v1/admin/runs?status=running&limit=1");
  const queued = useOffsetPage<AdminRun>("/api/v1/admin/runs?status=queued&limit=1");
  const waiting = useOffsetPage<AdminRun>("/api/v1/admin/runs?status=waiting&limit=1");
  const [edits, setEdits] = useState<Record<string, AdminAgent>>({});

  const list = useMemo(
    () => (agents.data ?? []).map((a) => edits[a.key] ?? a),
    [agents.data, edits],
  );
  const totals = useMemo(
    () =>
      list.reduce(
        (t, a) => ({
          runs: t.runs + a.runs,
          model: t.model + a.modelRuns,
          held: t.held + a.skipped + a.waiting,
          failed: t.failed + a.failed,
        }),
        { runs: 0, model: 0, held: 0, failed: 0 },
      ),
    [list],
  );

  return (
    <AdminPage
      title="Agents"
      subtitle="These are the background agents for every site. Each agent has one setup that all sites share, and each site gets its own run every few days. A cheap check runs first, and the model runs only when the check finds new work for that site."
    >
      <StatRow>
        <Stat
          label="Running now"
          value={running.page?.pagination.total ?? "—"}
          hint={`${queued.page?.pagination.total ?? 0} queued · ${waiting.page?.pagination.total ?? 0} waiting for an input`}
        />
        <Stat
          label="Runs, last 7 days"
          value={totals.runs.toLocaleString("en-US")}
          hint={
            totals.runs
              ? `${Math.round((totals.held / totals.runs) * 100)}% stopped by the check, with no model call`
              : undefined
          }
        />
        <Stat label="Model ran, 7 days" value={totals.model.toLocaleString("en-US")} />
        <Stat label="Failed runs, 7 days" value={totals.failed} tone={totals.failed ? "bad" : undefined} />
      </StatRow>

      {agents.error ? (
        <p className="text-sm text-bad">{agents.error}</p>
      ) : !agents.data ? (
        <Spinner />
      ) : (
        <AgentsTab agents={list} onChange={(a) => setEdits((prev) => ({ ...prev, [a.key]: a }))} />
      )}
    </AdminPage>
  );
}
