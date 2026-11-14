"use client";

import { useState } from "react";
import { Search } from "lucide-react";
import { Spinner } from "@/components/ui";
import { cn } from "@/lib/utils";
import { AdminPage, Pager, Stat, StatRow, TD, TH, money, useOffsetPage, when } from "../admin-shared";

interface AdminUser {
  id: string;
  email: string;
  name: string | null;
  isActive: boolean;
  createdAt: string;
  sites: number;
  balanceMicros: number;
  recentRuns: number;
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
      subtitle="Everyone with an account and what they use."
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
          label="Agents ran in 7 days"
          value={rows.filter((u) => u.recentRuns > 0).length}
          hint="users with at least one run"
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
                  <th className={cn(TH, "text-right")}>Credit balance</th>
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
                      <td className={cn(TD, "text-right tabular-nums")}>{money(u.balanceMicros)}</td>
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
