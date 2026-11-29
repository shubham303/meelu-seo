"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Download, ExternalLink, FileText, Loader2, Trash2 } from "lucide-react";
import { Button, Input, Select, Spinner } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import {
  FILE_STATUS,
  MAX_UPLOAD_BYTES,
  REPORT_KINDS,
  fileSize,
  shortDate,
  uploadForm,
  type ClientFile,
  type ClientReport,
  type PortalMe,
} from "@/app/portal/portal-data";
import { AdminPage } from "../../admin-shared";

function WebsiteField({ base, current, onSaved }: { base: string; current: string | null; onSaved: () => void }) {
  const [value, setValue] = useState(current ?? "");
  const [busy, setBusy] = useState(false);

  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await api(base, { method: "PATCH", body: { website: value.trim() || null } });
      onSaved();
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-wrap items-center gap-2">
      <Input
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder="example.com"
        aria-label="Client website"
        className="max-w-xs"
      />
      <Button type="submit" variant="outline" disabled={busy || value.trim() === (current ?? "")}>
        Save website
      </Button>
    </form>
  );
}

function ShareReport({ base, onShared }: { base: string; onShared: () => void }) {
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState("monthly");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  function pick(f: File | null) {
    setDone(false);
    if (f && f.size > MAX_UPLOAD_BYTES) {
      setError("That PDF is over 25 MB.");
      return;
    }
    setError(null);
    setFile(f);
    if (f && !title) setTitle(f.name.replace(/\.pdf$/i, "").replace(/[-_]+/g, " "));
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Choose the report PDF first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("title", title.trim());
      form.append("kind", kind);
      await uploadForm<ClientReport>(`${base}/reports`, form);
      setTitle("");
      setFile(null);
      setDone(true);
      onShared();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sharing failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4 rounded-2xl border border-edge bg-panel p-6">
      <h2 className="text-base font-semibold">Share a report</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="flex flex-col gap-1.5 text-sm font-semibold">
          Title
          <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="November 2026 report" required />
        </label>
        <label className="flex flex-col gap-1.5 text-sm font-semibold">
          Kind
          <Select value={kind} onChange={(e) => setKind(e.target.value)}>
            {Object.entries(REPORT_KINDS).map(([k, label]) => (
              <option key={k} value={k}>
                {label}
              </option>
            ))}
          </Select>
        </label>
      </div>
      <label className="flex min-h-[130px] cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-indigo-300 bg-[#f8f9ff] p-5 text-center">
        <FileText size={30} className="text-accent" aria-hidden />
        <span className="text-[15px] font-semibold">
          {file ? file.name : <>Drop the PDF here, or <span className="text-accent-hi underline">choose a file</span></>}
        </span>
        <span className="text-[13px] text-faint">
          {file ? fileSize(file.size) : "PDF only. The client sees it exactly as you upload it."}
        </span>
        <input type="file" accept="application/pdf" className="sr-only" onChange={(e) => pick(e.target.files?.[0] ?? null)} />
      </label>
      {error && <p className="text-sm text-bad">{error}</p>}
      {done && <p className="text-sm font-medium text-good">Shared. The client can see it now.</p>}
      <div className="flex justify-end">
        <Button type="submit" disabled={busy}>
          {busy && <Loader2 size={15} className="animate-spin" />} Share with client
        </Button>
      </div>
    </form>
  );
}

export default function AdminClient() {
  const { id } = useParams<{ id: string }>();
  const base = `/api/v1/admin/clients/${encodeURIComponent(id)}`;
  const me = useApi<PortalMe>(base);
  const reports = usePagedApi<ClientReport>(`${base}/reports?page_size=100`);
  const files = usePagedApi<ClientFile>(`${base}/files?page_size=100`);

  async function removeReport(r: ClientReport) {
    if (!window.confirm(`Remove "${r.title}"? The client will no longer see it.`)) return;
    await api(`${base}/reports/${r.id}`, { method: "DELETE" });
    await reports.refresh();
  }

  async function setStatus(f: ClientFile, status: ClientFile["status"]) {
    await api(`${base}/files/${f.id}`, { method: "PATCH", body: { status } });
    await files.refresh();
  }

  return (
    <AdminPage
      title={me.data ? me.data.name || me.data.email : "Client"}
      subtitle={me.data ? me.data.email : "Loading…"}
      actions={
        <Link href="/dashboard/admin/clients" className="text-sm font-medium text-accent">
          All clients
        </Link>
      }
    >
      {me.error ? (
        <p className="text-sm text-bad">{me.error}</p>
      ) : (
        <>
          <div className="flex flex-col gap-2">
            <span className="text-sm font-semibold">Website shown to the client</span>
            <WebsiteField key={me.data?.website ?? ""} base={base} current={me.data?.website ?? null} onSaved={() => void me.refresh()} />
          </div>
          <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
            <div className="flex flex-col gap-6">
              <ShareReport base={base} onShared={() => void reports.refresh()} />
              <section className="flex flex-col gap-2 rounded-2xl border border-edge bg-panel p-6">
                <h2 className="mb-1 text-base font-semibold">Shared reports</h2>
                {reports.loading && !reports.data ? (
                  <Spinner />
                ) : (reports.data?.data ?? []).length === 0 ? (
                  <p className="text-sm text-faint">Nothing shared yet.</p>
                ) : (
                  (reports.data?.data ?? []).map((r) => (
                    <div key={r.id} className="flex items-center gap-3 border-b border-panel2 py-2.5 last:border-0">
                      <FileText size={18} className="flex-none text-bad" aria-hidden />
                      <div className="min-w-0 flex-1">
                        <div className="truncate text-sm font-semibold">{r.title}</div>
                        <div className="text-xs text-faint">
                          {REPORT_KINDS[r.kind] ?? r.kind} · {fileSize(r.byteSize)} · {shortDate(r.createdAt)}
                        </div>
                      </div>
                      <a
                        href={`${base}/reports/${r.id}/file`}
                        target="_blank"
                        rel="noopener"
                        aria-label={`Open ${r.title}`}
                        className="flex h-9 w-9 items-center justify-center rounded-md text-sub hover:bg-panel2"
                      >
                        <ExternalLink size={16} />
                      </a>
                      <button
                        type="button"
                        aria-label={`Remove ${r.title}`}
                        onClick={() => void removeReport(r)}
                        className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-md text-sub hover:bg-panel2 hover:text-bad"
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  ))
                )}
              </section>
            </div>
            <section className="flex flex-col gap-1 rounded-2xl border border-edge bg-panel p-5">
              <h2 className="mb-2 text-base font-semibold">Client files</h2>
              {files.loading && !files.data ? (
                <Spinner />
              ) : (files.data?.data ?? []).length === 0 ? (
                <p className="text-sm text-faint">The client has not sent anything yet.</p>
              ) : (
                (files.data?.data ?? []).map((f) => {
                  const status = FILE_STATUS[f.status] ?? FILE_STATUS.received;
                  return (
                    <div key={f.id} className="flex flex-col gap-2 border-b border-panel2 py-3 last:border-0">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="truncate text-sm font-semibold">{f.fileName}</div>
                          <div className="text-xs text-faint">
                            {fileSize(f.byteSize)} · {shortDate(f.createdAt)}
                          </div>
                        </div>
                        <a
                          href={`${base}/files/${f.id}/file`}
                          aria-label={`Download ${f.fileName}`}
                          onClick={() => {
                            if (f.status === "received") void setStatus(f, "seen");
                          }}
                          className="flex h-10 w-10 flex-none items-center justify-center rounded-lg border border-edge hover:bg-panel2"
                        >
                          <Download size={16} />
                        </a>
                      </div>
                      {f.note && <p className="text-[13px] text-sub">&ldquo;{f.note}&rdquo;</p>}
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={cn("rounded-full px-2.5 py-0.5 text-xs font-semibold", status.className)}>
                          {status.label}
                        </span>
                        {f.status !== "used" && (
                          <button
                            type="button"
                            onClick={() => void setStatus(f, "used")}
                            className="cursor-pointer text-xs font-medium text-accent hover:text-accent-hi"
                          >
                            Mark used
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </section>
          </div>
        </>
      )}
    </AdminPage>
  );
}
