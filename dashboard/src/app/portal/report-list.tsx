"use client";

import Link from "next/link";
import { FileText } from "lucide-react";
import { REPORT_KINDS, fileSize, shortDate, type ClientReport } from "./portal-data";

export function ReportList({ reports }: { reports: ClientReport[] }) {
  return (
    <ul className="flex flex-col">
      {reports.map((r, i) => (
        <li key={r.id} className={i < reports.length - 1 ? "border-b border-panel2" : undefined}>
          <Link href={`/portal/reports/${r.id}`} className="flex min-h-[60px] items-center gap-3.5 px-1 py-2 hover:bg-bg">
            <span className="flex h-9 w-9 flex-none items-center justify-center rounded-lg bg-red-50 text-bad">
              <FileText size={18} aria-hidden />
            </span>
            <span className="flex min-w-0 flex-1 flex-col">
              <span className="truncate text-[15px] font-semibold text-ink">{r.title}</span>
              <span className="text-[13px] text-faint">
                {REPORT_KINDS[r.kind] ?? "Report"} · {fileSize(r.byteSize)}
              </span>
            </span>
            <span className="flex-none text-[13px] text-faint">{shortDate(r.createdAt)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
