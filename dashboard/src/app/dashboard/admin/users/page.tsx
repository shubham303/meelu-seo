"use client";

import { useState } from "react";
import { Loader2, Plus, Search } from "lucide-react";
import { Spinner } from "@/components/ui";
import { api } from "@/lib/use-api";
import type { Credits } from "@/features/plan/plan-api";
import { cn } from "@/lib/utils";
import { AdminPage, Pager, Stat, StatRow, TD, TH, useOffsetPage, when } from "../admin-shared";

interface AdminUser {
  id: string;
  email: string;
  name: string | null;
  isActive: boolean;
  createdAt: string;
  sites: number;
  recentRuns: number;
  plan: AdminPlan;
  credits: Credits;
}

interface AdminPlan {
  key: string;
  status: string;
  period: "monthly" | "yearly" | null;
  currentPeriodEnd: string | null;
}

function PlanCell({ plan }: { plan: AdminPlan }) {
  const parts = [plan.status !== "none" ? plan.status : null, plan.period].filter(Boolean);
  return (
    <div>
      <div className="capitalize text-ink">{plan.key}</div>
      {(parts.length > 0 || plan.currentPeriodEnd) && (
        <div className="text-xs text-faint">
          {parts.join(" · ")}
          {plan.currentPeriodEnd
            ? ` · until ${new Date(plan.currentPeriodEnd).toLocaleDateString("en-US", { month: "short", day: "numeric" })}`
            : ""}
        </div>
      )}
    </div>
  );
}

function count(n: number): string {
  return n.toLocaleString("en-US");
}

function CreditsCell({ user, onSaved }: { user: AdminUser; onSaved: () => Promise<void> }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { credits } = user;

  const save = async (amount: number) => {
    setBusy(true);
    setError(null);
    try {
      await api(`/api/v1/admin/users/${user.id}/credits`, {
        method: "POST",
        body: { credits: amount, ...(note.trim() ? { note: note.trim() } : {}) },
      });
      await onSaved();
      setEditing(false);
      setValue("");
      setNote("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not add the credits.");
    } finally {
      setBusy(false);
    }
  };

  if (editing) {
    const parsed = Number(value);
    const valid = Number.isInteger(parsed) && parsed >= 1 && parsed <= 1_000_000;
    return (
      <form
        className="flex flex-col items-end gap-1.5"
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) void save(parsed);
        }}
      >
        <div className="flex items-center gap-1.5">
          <input
            autoFocus
            type="number"
            min={1}
            max={1_000_000}
            step={1}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="Credits"
            aria-label={`Credits to add for ${user.email}`}
            className="w-24 rounded-lg border border-edge2 bg-panel px-2 py-1 text-right text-sm tabular-nums outline-none focus:border-accent"
          />
          <button
            type="submit"
            disabled={!valid || busy}
            className="cursor-pointer rounded-lg bg-accent px-2.5 py-1 text-xs font-semibold text-white disabled:opacity-50"
          >
            {busy ? <Loader2 size={12} className="animate-spin" /> : "Add"}
          </button>
        </div>
        <input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Reason (optional)"
          aria-label={`Reason for adding credits for ${user.email}`}
          maxLength={200}
          className="w-44 rounded-lg border border-edge2 bg-panel px-2 py-1 text-xs outline-none focus:border-accent"
        />
        <button type="button" onClick={() => setEditing(false)} className="cursor-pointer text-xs text-sub">
          Cancel
        </button>
        {error && <span className="text-xs text-bad">{error}</span>}
      </form>
    );
  }

  return (
    <div className="flex items-center justify-end gap-2">
      <div className="text-right">
        <div className={cn("tabular-nums", credits.empty ? "font-semibold text-bad" : "text-ink")}>
          {count(credits.balance)} <span className="text-faint">left</span>
        </div>
        <div className="text-xs text-faint tabular-nums">{count(credits.usedThisMonth)} used this month</div>
      </div>
      <button
        type="button"
        onClick={() => setEditing(true)}
        title="Add credits"
        aria-label={`Add credits for ${user.email}`}
        className="cursor-pointer rounded-lg p-1 text-faint hover:bg-panel2 hover:text-ink"
      >
        <Plus size={13} />
      </button>
    </div>
  );
}

const PAGE = 100;

function status(u: AdminUser): { label: string; cls: string } {
  if (!u.isActive) return { label: "Disabled", cls: "bg-bad/10 text-bad" };
  if (u.sites === 0) return { label: "No site yet", cls: "bg-warn/10 text-warn" };
  if (u.recentRuns === 0) return { label: "Quiet", cls: "bg-panel2 text-sub" };
  return { label: "Active", cls: "bg-good/10 text-good" };
}

export default function AdminUsersPage() {
  const [offset, setOffset] = useState(0);
  const [q, setQ] = useState("");
  const users = useOffsetPage<AdminUser>(`/api/v1/admin/users?limit=${PAGE}&offset=${offset}`);
  const rows = users.page?.data ?? [];
  const needle = q.trim().toLowerCase();
  const shown = needle
    ? rows.filter((u) => u.email.toLowerCase().includes(needle) || (u.name ?? "").toLowerCase().includes(needle))
    : rows;
  const [weekAgo] = useState(() => Date.now() - 7 * 24 * 60 * 60 * 1000);
  const partial = (users.page?.pagination.total ?? 0) > rows.length;

  return (
    <AdminPage
      title="Users"
      subtitle="See everyone with an account and what they use."
      actions={
        <label className="flex min-h-[38px] flex-[0_1_300px] items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-2.5">
          <Search size={16} className="text-faint" aria-hidden />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Find by email or name"
            aria-label="Find a user"
            className="min-w-0 flex-1 border-0 bg-transparent text-sm text-ink outline-none"
          />
        </label>
      }
    >
      <StatRow>
        <Stat label="Users" value={users.page?.pagination.total ?? "—"} />
        <Stat
          label="Joined in 7 days"
          value={rows.filter((u) => new Date(u.createdAt).getTime() > weekAgo).length}
          hint={partial ? "of the users on this page" : undefined}
        />
        <Stat
          label="No website yet"
          value={rows.filter((u) => u.sites === 0).length}
          hint="stopped before adding a site"
        />
        <Stat
          label="On a plan"
          value={rows.filter((u) => u.plan.key !== "free").length}
          hint={partial ? "of the users on this page" : undefined}
        />
        <Stat
          label="Out of credits"
          value={rows.filter((u) => u.plan.key !== "free" && u.credits.empty).length}
          hint={partial ? "of the users on this page" : undefined}
        />
      </StatRow>
      <section className="rounded-2xl border border-edge bg-panel p-1.5">
        {users.error && <p className="p-3 text-sm text-bad">{users.error}</p>}
        {!users.page ? (
          <Spinner className="py-10" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse">
              <thead>
                <tr className="border-b border-edge">
                  <th className={TH}>User</th>
                  <th className={TH}>Joined</th>
                  <th className={cn(TH, "text-right")}>Sites</th>
                  <th className={cn(TH, "text-right")}>Agent runs 7d</th>
                  <th className={TH}>Plan</th>
                  <th className={cn(TH, "text-right")}>Credits</th>
                  <th className={TH}>Status</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((u) => {
                  const s = status(u);
                  return (
                    <tr key={u.id} className="border-b border-panel2">
                      <td className={TD}>
                        <div className="font-semibold text-ink">{u.email}</div>
                        {u.name && <div className="text-xs text-faint">{u.name}</div>}
                      </td>
                      <td className={cn(TD, "whitespace-nowrap text-sub")}>{when(u.createdAt)}</td>
                      <td className={cn(TD, "text-right tabular-nums")}>{u.sites}</td>
                      <td className={cn(TD, "text-right tabular-nums")}>{u.recentRuns}</td>
                      <td className={cn(TD, "text-[13px]")}>
                        <PlanCell plan={u.plan} />
                      </td>
                      <td className={cn(TD, "text-right text-[13px]")}>
                        <CreditsCell user={u} onSaved={users.refresh} />
                      </td>
                      <td className={TD}>
                        <span className={cn("rounded-full px-2.5 text-xs font-semibold leading-5", s.cls)}>{s.label}</span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {shown.length === 0 && <p className="py-8 text-center text-sm text-sub">No users match.</p>}
          </div>
        )}
        <Pager pagination={users.page?.pagination} onOffset={setOffset} />
      </section>
    </AdminPage>
  );
}
