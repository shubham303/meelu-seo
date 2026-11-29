"use client";

import { useState, type DragEvent, type FormEvent } from "react";
import { Loader2, Lock, Trash2, Upload, X } from "lucide-react";
import { Spinner } from "@/components/ui";
import { usePagedApi, api } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import {
  FILE_STATUS,
  MAX_UPLOAD_BYTES,
  fileSize,
  shortDate,
  uploadForm,
  type ClientFile,
} from "../portal-data";

export default function PortalFiles() {
  const [picked, setPicked] = useState<File[]>([]);
  const [note, setNote] = useState("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null);
  const { data, loading, refresh } = usePagedApi<ClientFile>("/api/v1/portal/files?page_size=100");
  const files = data?.data ?? [];

  function add(list: FileList | null) {
    if (!list) return;
    const next = Array.from(list);
    const tooBig = next.find((f) => f.size > MAX_UPLOAD_BYTES);
    setError(tooBig ? `${tooBig.name} is over 25 MB. Send a smaller file or split it.` : null);
    setSent(null);
    setPicked((cur) => [...cur, ...next.filter((f) => f.size <= MAX_UPLOAD_BYTES)]);
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    add(e.dataTransfer.files);
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!picked.length) {
      setError("Choose at least one file first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      for (const file of picked) {
        const form = new FormData();
        form.append("file", file);
        if (note.trim()) form.append("note", note.trim());
        await uploadForm<ClientFile>("/api/v1/portal/files", form);
      }
      setSent(picked.length === 1 ? "Sent. Your team will take a look." : `${picked.length} files sent. Your team will take a look.`);
      setPicked([]);
      setNote("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "The upload failed, so please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(file: ClientFile) {
    try {
      await api(`/api/v1/portal/files/${file.id}`, { method: "DELETE" });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the file.");
    }
  }

  return (
    <div className="flex max-w-[960px] flex-col gap-6">
      <header className="flex flex-col gap-2">
        <h1 className="font-display text-[32px] font-bold">Send us files</h1>
        <p className="max-w-[680px] text-base leading-relaxed text-sub">
          Send anything that helps us do your SEO: price lists, photos, brand guides, reports from other tools, or notes
          about your business. Your team reads every file.
        </p>
      </header>

      <form onSubmit={submit} className="flex flex-col gap-[18px] rounded-[18px] border border-edge bg-panel p-6">
        <h2 className="text-lg font-semibold">Send something new</h2>
        <label
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={cn(
            "flex min-h-[180px] cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed p-6 text-center transition-colors",
            dragging ? "border-accent bg-accent-soft" : "border-indigo-300 bg-[#f8f9ff]",
          )}
        >
          <Upload size={36} className="text-accent" aria-hidden />
          <span className="text-[17px] font-semibold">
            Drop files here, or <span className="text-accent-hi underline">choose files</span>
          </span>
          <span className="text-sm text-faint">Any file type. Up to 25 MB each.</span>
          <input
            type="file"
            multiple
            className="sr-only"
            onChange={(e) => {
              add(e.target.files);
              e.target.value = "";
            }}
          />
        </label>
        {picked.length > 0 && (
          <ul className="flex flex-col gap-2">
            {picked.map((f, i) => (
              <li key={`${f.name}-${i}`} className="flex items-center justify-between gap-3 rounded-[10px] border border-edge px-3.5 py-2.5 text-sm">
                <span className="min-w-0 truncate font-medium">
                  {f.name} <span className="font-normal text-faint">{fileSize(f.size)}</span>
                </span>
                <button
                  type="button"
                  aria-label={`Remove ${f.name}`}
                  onClick={() => setPicked((cur) => cur.filter((_, j) => j !== i))}
                  className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-md text-faint hover:bg-panel2 hover:text-ink"
                >
                  <X size={16} />
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="flex flex-col gap-2">
          <label htmlFor="note" className="text-sm font-semibold">
            Add a note <span className="font-normal text-faint">(optional)</span>
          </label>
          <textarea
            id="note"
            rows={3}
            maxLength={2000}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="What is this, and what should we do with it?"
            className="resize-y rounded-[10px] border border-edge2 px-3.5 py-3 text-[15px] text-ink outline-none focus:border-accent"
          />
        </div>
        {error && <p className="text-sm text-bad">{error}</p>}
        {sent && <p className="text-sm font-medium text-good">{sent}</p>}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <span className="flex items-center gap-2.5 text-sm text-sub">
            <Lock size={16} aria-hidden /> Please do not send passwords. If we need access to a tool, we will ask you to
            invite us.
          </span>
          <button
            type="submit"
            disabled={busy}
            className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-[10px] bg-accent px-[22px] text-[15px] font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
          >
            {busy && <Loader2 size={16} className="animate-spin" aria-hidden />}
            {busy ? "Sending…" : "Send to my team"}
          </button>
        </div>
      </form>

      <section aria-labelledby="sent" className="flex flex-col gap-3">
        <h2 id="sent" className="text-lg font-semibold">
          Files you sent
        </h2>
        {loading ? (
          <div className="flex justify-center py-8">
            <Spinner />
          </div>
        ) : files.length === 0 ? (
          <p className="text-sm text-faint">Nothing sent yet.</p>
        ) : (
          <div className="overflow-x-auto rounded-2xl border border-edge bg-panel">
            <table className="w-full min-w-[640px] border-collapse text-sm">
              <thead>
                <tr className="text-left text-[13px] text-faint">
                  <th className="border-b border-edge px-[18px] py-3 font-semibold">File</th>
                  <th className="border-b border-edge px-[18px] py-3 font-semibold">Your note</th>
                  <th className="border-b border-edge px-[18px] py-3 font-semibold">Sent</th>
                  <th className="border-b border-edge px-[18px] py-3 font-semibold">Status</th>
                  <th className="border-b border-edge px-[18px] py-3">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {files.map((f) => {
                  const status = FILE_STATUS[f.status] ?? FILE_STATUS.received;
                  return (
                    <tr key={f.id} className="border-b border-panel2 last:border-0">
                      <td className="px-[18px] py-3.5">
                        <a href={`/api/v1/portal/files/${f.id}/file`} className="font-semibold text-ink hover:text-accent">
                          {f.fileName}
                        </a>
                        <div className="text-xs text-faint">{fileSize(f.byteSize)}</div>
                      </td>
                      <td className="max-w-[280px] px-[18px] py-3.5 text-sub">{f.note ?? "—"}</td>
                      <td className="px-[18px] py-3.5 whitespace-nowrap text-sub">{shortDate(f.createdAt)}</td>
                      <td className="px-[18px] py-3.5">
                        <span className={cn("rounded-full px-2.5 py-1 text-xs font-semibold whitespace-nowrap", status.className)}>
                          {status.label}
                        </span>
                      </td>
                      <td className="px-[18px] py-3.5 text-right">
                        {f.status === "received" && (
                          <button
                            type="button"
                            aria-label={`Remove ${f.fileName}`}
                            onClick={() => void remove(f)}
                            className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-md text-faint hover:bg-panel2 hover:text-bad"
                          >
                            <Trash2 size={16} />
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
