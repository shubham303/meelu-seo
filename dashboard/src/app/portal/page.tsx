"use client";

import Link from "next/link";
import { Download } from "lucide-react";
import { Spinner } from "@/components/ui";
import { useApi, usePagedApi } from "@/lib/use-api";
import { fileSize, shortDate, type ClientFile, type ClientReport, type PortalMe } from "./portal-data";
import { ReportList } from "./report-list";

function PdfThumb() {
  return (
    <div
      aria-hidden
      className="flex h-[156px] w-[120px] flex-none flex-col gap-2 rounded-lg border border-edge bg-panel p-3.5 shadow-[0_6px_18px_-8px_rgba(15,23,42,0.25)]"
    >
      <div className="h-2.5 w-[70%] rounded-sm bg-accent" />
      <div className="h-1.5 w-full rounded-sm bg-edge" />
      <div className="h-1.5 w-[90%] rounded-sm bg-edge" />
      <div className="h-1.5 w-[95%] rounded-sm bg-edge" />
      <div className="mt-1 h-8 w-full rounded bg-panel2" />
      <div className="mt-auto self-start rounded-sm bg-bad px-1.5 py-0.5 text-[10px] font-bold text-white">PDF</div>
    </div>
  );
}

export default function PortalHome() {
  const { data: me } = useApi<PortalMe>("/api/v1/portal/me");
  const reports = usePagedApi<ClientReport>("/api/v1/portal/reports?page_size=6");
  const files = usePagedApi<ClientFile>("/api/v1/portal/files?page_size=1");
  const list = reports.data?.data ?? [];
  const latest = list[0];
  const lastFile = files.data?.data[0];
  const firstName = me?.name?.split(" ")[0];

  return (
    <div className="flex max-w-[1000px] flex-col gap-7">
      <header className="flex flex-col gap-1.5">
        <h1 className="font-display text-[32px] font-bold">{firstName ? `Welcome back, ${firstName}` : "Welcome back"}</h1>
        <p className="text-base text-sub">Your SEO team checks your site every day and shares reports with you here.</p>
      </header>

      {reports.loading ? (
        <div className="flex justify-center py-16">
          <Spinner />
        </div>
      ) : latest ? (
        <section aria-labelledby="latest" className="flex flex-wrap items-center gap-7 rounded-[18px] border border-edge bg-panel p-7">
          <PdfThumb />
          <div className="flex min-w-0 flex-[1_1_300px] flex-col gap-2.5">
            <span className="text-[13px] font-semibold tracking-[0.05em] text-accent-hi uppercase">
              Latest report · shared {shortDate(latest.createdAt)}
            </span>
            <h2 id="latest" className="font-display text-[26px] font-bold">
              {latest.title}
            </h2>
            <span className="text-sm text-faint">
              PDF · {fileSize(latest.byteSize)}
              {latest.sharedByName ? ` · from ${latest.sharedByName}` : ""}
            </span>
            <div className="mt-1.5 flex flex-wrap gap-2.5">
              <Link
                href={`/portal/reports/${latest.id}`}
                className="inline-flex min-h-11 items-center rounded-[10px] bg-accent px-5 text-[15px] font-semibold text-white hover:bg-accent-hi"
              >
                Open report
              </Link>
              <a
                href={`/api/v1/portal/reports/${latest.id}/file?download=true`}
                className="inline-flex min-h-11 items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-4 text-[15px] font-semibold text-ink hover:bg-bg"
              >
                <Download size={16} aria-hidden /> Download
              </a>
            </div>
          </div>
        </section>
      ) : (
        <section className="flex flex-col gap-2 rounded-[18px] border border-dashed border-edge2 bg-panel p-8">
          <h2 className="font-display text-xl font-bold">Your first report is on its way</h2>
          <p className="max-w-xl text-[15px] leading-relaxed text-sub">
            We are looking at your site now. When your SEO team shares a report, it shows up here.
          </p>
        </section>
      )}

      <div className="grid items-start gap-5 md:grid-cols-2">
        <section aria-labelledby="past" className="flex flex-col gap-1.5 rounded-[18px] border border-edge bg-panel p-6">
          <div className="mb-2 flex items-center justify-between">
            <h2 id="past" className="text-lg font-semibold">
              All reports
            </h2>
            {(reports.data?.pagination.total ?? 0) > list.length && (
              <Link href="/portal/reports" className="text-sm font-medium text-accent">
                See all
              </Link>
            )}
          </div>
          {list.length ? <ReportList reports={list} /> : <p className="text-sm text-faint">No reports yet.</p>}
        </section>
        <section aria-labelledby="send" className="flex flex-col gap-3 rounded-[18px] border border-edge bg-panel p-6">
          <h2 id="send" className="text-lg font-semibold">
            Have something for us?
          </h2>
          <p className="text-[15px] leading-relaxed text-sub">
            Price lists, photos, brand guides, reports from other tools or notes about your business. Anything helps.
          </p>
          <Link
            href="/portal/files"
            className="inline-flex min-h-11 items-center self-start rounded-[10px] border border-edge2 px-[18px] text-[15px] font-semibold text-ink hover:bg-bg"
          >
            Send us files
          </Link>
          {lastFile && (
            <span className="text-[13px] text-faint">
              Last file sent: {lastFile.fileName}, {shortDate(lastFile.createdAt)}
            </span>
          )}
        </section>
      </div>
    </div>
  );
}
