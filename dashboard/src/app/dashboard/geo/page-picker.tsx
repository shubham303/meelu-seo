"use client";

import { useEffect, useRef, useState } from "react";
import { Search as SearchIcon, X } from "lucide-react";
import { apiPaged } from "@/lib/use-api";
import type { SitePage } from "@/lib/types";
import { pathOf } from "./lib";

export function PagePicker({
  pageUrl,
  disabled,
  onPick,
}: {
  pageUrl?: string;
  disabled: boolean;
  onPick: (pageId: string | null) => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState("");
  const [hits, setHits] = useState<SitePage[]>([]);
  const [saving, setSaving] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const q = text.trim();
    const t = setTimeout(async () => {
      if (!q) {
        setHits([]);
        return;
      }
      try {
        const params = new URLSearchParams({ pageSize: "8", sort: "score:desc" });
        params.set(q.startsWith("/") || q.includes(".") ? "urlContains" : "titleContains", q);
        const res = await apiPaged<SitePage>(`/api/v1/site/pages?${params.toString()}`);
        setHits(res.data);
      } catch {
        setHits([]);
      }
    }, 250);
    return () => clearTimeout(t);
  }, [text]);

  useEffect(() => {
    if (!editing) return;
    const onDown = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setEditing(false);
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [editing]);

  const pick = async (pageId: string | null) => {
    setSaving(true);
    try {
      await onPick(pageId);
      setEditing(false);
      setText("");
    } finally {
      setSaving(false);
    }
  };

  const busy = disabled || saving;

  return (
    <div ref={boxRef} className="relative mb-5 max-w-3xl rounded-xl border border-edge px-3 py-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0 text-[13px]">
          <span className="text-sub">Your page for this question · </span>
          {pageUrl ? (
            <a href={pageUrl} target="_blank" rel="noreferrer" className="break-all text-accent hover:underline">
              {pathOf(pageUrl)}
            </a>
          ) : (
            <span className="text-ink">none picked, the check judges the closest pages it finds</span>
          )}
        </div>
        <div className="flex items-center gap-3 text-[12.5px] font-medium">
          <button
            type="button"
            disabled={busy}
            onClick={() => setEditing((v) => !v)}
            className="cursor-pointer text-accent hover:underline disabled:cursor-default disabled:opacity-50"
          >
            {pageUrl ? "Change" : "Pick a page"}
          </button>
          {pageUrl && (
            <button
              type="button"
              disabled={busy}
              onClick={() => void pick(null)}
              className="inline-flex cursor-pointer items-center gap-1 text-sub hover:text-bad disabled:cursor-default disabled:opacity-50"
            >
              <X size={12} /> Clear
            </button>
          )}
        </div>
      </div>
      {editing && (
        <div className="relative mt-2">
          <SearchIcon className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-faint" />
          <input
            autoFocus
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Search your pages by title, or type a path like /tools/…"
            className="w-full rounded-lg border border-edge2 bg-panel py-2 pl-9 pr-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
          />
          {hits.length > 0 && (
            <div className="absolute right-0 top-full z-20 mt-1 w-full overflow-hidden rounded-xl border border-edge2 bg-panel shadow-lg">
              {hits.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  disabled={busy}
                  onClick={() => void pick(p.id)}
                  className="block w-full cursor-pointer px-3 py-2 text-left transition-colors hover:bg-panel2"
                >
                  <span className="block truncate text-sm text-ink">{p.title || p.url}</span>
                  <span className="block truncate text-xs text-faint">{p.url}</span>
                </button>
              ))}
            </div>
          )}
          <p className="mt-1.5 text-[12px] text-sub">
            Picking a page re-checks the question. It reuses the last check&apos;s AI answers when they are under a week old, so only the new page is judged.
          </p>
        </div>
      )}
    </div>
  );
}
