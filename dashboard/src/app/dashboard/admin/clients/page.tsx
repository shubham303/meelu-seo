"use client";

import { useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import { AdminPage, TD, TH, when } from "../admin-shared";

export interface ClientSummary {
  userId: string;
  email: string;
  name: string;
  website: string | null;
  reports: number;
  files: number;
  newFiles: number;
  lastReportAt: string | null;
  joinedAt: string;
}

export default function AdminClients() {
  const [q, setQ] = useState("");
  const { data, loading } = useApi<ClientSummary[]>(
    `/api/v1/admin/clients${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`,
  );
  const clients = data ?? [];

  return (
    <AdminPage title="Clients" subtitle="Everyone who signed in with Google. Share reports and pick up the files they send.">
      <label className="flex max-w-md items-center gap-2 rounded-lg border border-edge2 bg-panel px-3">
        <Search size={16} className="text-faint" aria-hidden />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search by email, name or website"
          aria-label="Search clients"
          className="min-h-10 flex-1 bg-transparent text-sm outline-none"
        />
      </label>
      {loading && !data ? (
        <Spinner />
      ) : clients.length === 0 ? (
        <p className="text-sm text-faint">No clients yet. They appear here after they sign in.</p>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-edge bg-panel">
          <table className="w-full min-w-[720px]">
            <thead className="border-b border-edge">
              <tr>
                <th className={TH}>Client</th>
                <th className={TH}>Website</th>
                <th className={TH}>Reports</th>
                <th className={TH}>Files</th>
                <th className={TH}>Last report</th>
                <th className={TH}>Joined</th>
              </tr>
            </thead>
            <tbody>
              {clients.map((c) => (
                <tr key={c.userId} className="border-b border-panel2 last:border-0 hover:bg-bg">
                  <td className={TD}>
                    <Link href={`/dashboard/admin/clients/${c.userId}`} className="font-semibold text-ink hover:text-accent">
                      {c.name || c.email}
                    </Link>
                    <div className="text-xs text-faint">{c.email}</div>
                  </td>
                  <td className={TD}>{c.website ?? <span className="text-faint">—</span>}</td>
                  <td className={TD}>{c.reports}</td>
                  <td className={TD}>
                    {c.files}
                    {c.newFiles > 0 && (
                      <span className="ml-2 rounded-full bg-accent px-2 py-0.5 text-xs font-semibold text-white">{c.newFiles} new</span>
                    )}
                  </td>
                  <td className={TD}>{when(c.lastReportAt)}</td>
                  <td className={TD}>{when(c.joinedAt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AdminPage>
  );
}
