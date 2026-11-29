"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { ChevronLeft, Download, ExternalLink } from "lucide-react";
import { Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import { fileSize, shortDate, type ClientReport } from "../../portal-data";

export default function PortalReport() {
  const { id } = useParams<{ id: string }>();
  const { data: report, error } = useApi<ClientReport>(`/api/v1/portal/reports/${encodeURIComponent(id)}`);
  const fileUrl = `/api/v1/portal/reports/${encodeURIComponent(id)}/file`;

  return (
    <div className="flex max-w-[960px] flex-col gap-5">
      <Link href="/portal/reports" className="inline-flex min-h-8 items-center gap-1.5 self-start text-sm font-medium text-accent">
        <ChevronLeft size={16} aria-hidden /> All reports
      </Link>
      {error ? (
        <p className="text-sm text-bad">We could not find this report.</p>
      ) : !report ? (
        <div className="flex justify-center py-16">
          <Spinner />
        </div>
      ) : (
        <>
          <header className="flex flex-wrap items-end justify-between gap-4">
            <div className="flex flex-col gap-1.5">
              <h1 className="font-display text-[32px] leading-tight font-bold">{report.title}</h1>
              <span className="text-sm text-sub">
                Shared {report.sharedByName ? `by ${report.sharedByName} ` : ""}on {shortDate(report.createdAt)} · PDF ·{" "}
                {fileSize(report.byteSize)}
              </span>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <a
                href={fileUrl}
                target="_blank"
                rel="noopener"
                className="inline-flex min-h-11 items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-bg"
              >
                <ExternalLink size={16} aria-hidden /> Open in new tab
              </a>
              <a
                href={`${fileUrl}?download=true`}
                className="inline-flex min-h-11 items-center gap-2 rounded-[10px] bg-accent px-[18px] text-sm font-semibold text-white hover:bg-accent-hi"
              >
                <Download size={16} aria-hidden /> Download PDF
              </a>
            </div>
          </header>
          <section aria-label="Report PDF" className="overflow-hidden rounded-2xl border border-edge bg-slate-600">
            <iframe title={report.title} src={fileUrl} className="block h-[80vh] min-h-[560px] w-full bg-white" />
          </section>
          <p className="text-sm text-faint">
            Questions about this report?{" "}
            <a href="mailto:hello@meelu.tech" className="text-accent">
              Write to your team
            </a>
            .
          </p>
        </>
      )}
    </div>
  );
}
