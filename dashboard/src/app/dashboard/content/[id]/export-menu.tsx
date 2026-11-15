"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown } from "lucide-react";
import { Button } from "@/components/ui";
import { CONNECTIONS_HREF } from "@/components/desks";
import { useApi } from "@/lib/use-api";

interface AppConnections {
  desk: string;
  app: string;
  name: string;
  connections: { connectionId: string; status: string; label?: string | null }[];
}

export function ExportMenu({ onPick }: { onPick: (cms: string) => void }) {
  const [open, setOpen] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);
  const { data } = useApi<AppConnections[]>("/api/v1/connected-apps");
  const cmsList = (data ?? []).filter(
    (a) => a.desk === "cms" && a.connections.some((c) => c.status === "ACTIVE"),
  );

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  return (
    <div ref={boxRef} className="relative">
      <Button size="sm" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-haspopup="menu">
        Export to CMS <ChevronDown size={13} />
      </Button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 top-full z-30 mt-1 w-64 overflow-hidden rounded-xl border border-edge2 bg-panel shadow-lg"
        >
          <div className="border-b border-edge px-3 py-2 text-xs text-faint">It is saved as a draft, so nothing goes live.</div>
          {cmsList.length === 0 ? (
            <div className="px-3 py-3 text-[13px] text-sub">
              No CMS connected.{" "}
              <Link href={CONNECTIONS_HREF} className="font-semibold text-accent-hi">
                Connect Webflow, WordPress.com or Contentful
              </Link>
            </div>
          ) : (
            cmsList.map((c) => (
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
            ))
          )}
        </div>
      )}
    </div>
  );
}
