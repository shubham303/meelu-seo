"use client";

import { useState } from "react";
import { Button, Spinner } from "@/components/ui";
import { usePagedApi } from "@/lib/use-api";
import type { ClientReport } from "../portal-data";
import { ReportList } from "../report-list";

const PAGE_SIZE = 20;

export default function PortalReports() {
  const [page, setPage] = useState(1);
  const { data, loading } = usePagedApi<ClientReport>(`/api/v1/portal/reports?page=${page}&page_size=${PAGE_SIZE}`);
  const reports = data?.data ?? [];

  return (
    <div className="flex max-w-[900px] flex-col gap-6">
      <header className="flex flex-col gap-1.5">
        <h1 className="font-display text-[32px] font-bold">Reports</h1>
        <p className="text-base text-sub">Every report your SEO team has shared with you.</p>
      </header>
      <section className="rounded-[18px] border border-edge bg-panel p-6">
        {loading ? (
          <div className="flex justify-center py-10">
            <Spinner />
          </div>
        ) : reports.length ? (
          <ReportList reports={reports} />
        ) : (
          <p className="text-sm text-faint">No reports yet. Your first one is on its way.</p>
        )}
      </section>
      {data && (data.pagination.has_prev || data.pagination.has_next) && (
        <div className="flex gap-2">
          <Button variant="outline" disabled={!data.pagination.has_prev} onClick={() => setPage((p) => p - 1)}>
            Newer
          </Button>
          <Button variant="outline" disabled={!data.pagination.has_next} onClick={() => setPage((p) => p + 1)}>
            Older
          </Button>
        </div>
      )}
    </div>
  );
}
