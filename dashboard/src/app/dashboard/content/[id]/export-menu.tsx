"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronDown, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui";
import { useApi } from "@/lib/use-api";

export type ExportTarget = "cms" | "docs";

interface AppConnections {
  desk: string;
  app: string;
  name: string;
  connections: { connectionId: string; status: string; label?: string | null }[];
}

const TARGET: Record<ExportTarget, { button: string; note: string; savedLabel: string }> = {
  cms: {
    button: "Export to CMS",
    note: "Meelu saves it as a draft in your CMS, so nothing goes live.",
    savedLabel: "Open in your CMS",
  },
  docs: {
    button: "Export to docs",
    note: "Meelu saves it as a new page in Notion or Google Docs.",
    savedLabel: "Open in your docs",
  },
};

export function ExportMenu({
  target,
  savedUrl,
  onPick,
}: {
  target: ExportTarget;
  savedUrl: string | null;
  onPick: (app: string | null) => void;
}) {
  const [open, setOpen] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);
  const { data } = useApi<AppConnections[]>("/api/v1/connected-apps");
  const connected = (data ?? []).filter(
    (a) => a.desk === target && a.connections.some((c) => c.status === "ACTIVE"),
  );
  const copy = TARGET[target];

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  const click = () => {
    if (connected.length > 1) setOpen((v) => !v);
    else onPick(connected[0]?.name ?? null);
  };

  return (
    <div ref={boxRef} className="relative flex items-center gap-1">
      {savedUrl && (
        <a
          href={savedUrl}
          target="_blank"
          rel="noopener noreferrer"
          title={copy.savedLabel}
          aria-label={copy.savedLabel}
          className="rounded-lg p-1.5 text-accent-hi hover:bg-panel2"
        >
          <ExternalLink size={14} />
        </a>
      )}
      <Button size="sm" variant="outline" onClick={click} aria-expanded={open} aria-haspopup={connected.length > 1 ? "menu" : undefined}>
        {copy.button} {connected.length > 1 && <ChevronDown size={13} />}
      </Button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 top-full z-30 mt-1 w-64 overflow-hidden rounded-xl border border-edge2 bg-panel shadow-lg"
        >
          <div className="border-b border-edge px-3 py-2 text-xs text-faint">{copy.note}</div>
          {connected.map((c) => (
            <button
              key={c.app}
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                onPick(c.name);
              }}
              className="flex w-full flex-col px-3 py-2 text-left hover:bg-panel2 cursor-pointer"
            >
              <b className="text-[13px] text-ink">{c.name}</b>
              <span className="text-xs text-faint">
                {c.connections
                  .filter((x) => x.status === "ACTIVE")
                  .map((x) => x.label)
                  .filter(Boolean)
                  .join(", ") || "Connected"}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
