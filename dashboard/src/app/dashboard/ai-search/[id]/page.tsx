"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, RotateCw, Sparkles, Trash2 } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Button, ConfirmDelete, IconButton, PageHeader, Spinner } from "@/components/ui";
import { api, useApi } from "@/lib/use-api";
import type { GeoQuery } from "@/lib/types";
import { useAgentTasks } from "../../agent-tasks";
import { CheckBody, PrimaryAction } from "../check-body";
import { CheckProgress } from "../check-progress";
import { PagePicker } from "../page-picker";
import { isRunning } from "../lib";
import { isNoCredits } from "@/features/plan/plan-api";
import { UpgradeLink } from "@/features/plan/limits";

const POLL_MS = 3000;

export default function GeoQuestionPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { launchTask } = useAgentTasks();
  const { data: query, loading, error: loadError, refresh } = useApi<GeoQuery>(`/api/v1/geo/queries/${id}`);
  const [checking, setChecking] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [noCredits, setNoCredits] = useState(false);

  const running = query ? isRunning(query) : false;

  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => void refresh(), POLL_MS);
    return () => window.clearInterval(timer);
  }, [running, refresh]);

  const startCheck = async (reuseAnswers: boolean) => {
    setChecking(true);
    setError(null);
    setNoCredits(false);
    try {
      await api("/api/v1/geo/checks", { method: "POST", body: { queryIds: [id], reuseAnswers } });
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The check did not start.");
      setNoCredits(isNoCredits(e));
    } finally {
      setChecking(false);
    }
  };

  const pickPage = async (pageId: string | null) => {
    setError(null);
    setNoCredits(false);
    try {
      await api(`/api/v1/geo/queries/${id}`, { method: "PATCH", body: { pageId } });
    } catch (e) {
      setError(e instanceof Error ? e.message : "The page was not saved.");
      return;
    }
    await startCheck(true);
  };

  const stopTracking = async () => {
    setError(null);
    setNoCredits(false);
    try {
      await api(`/api/v1/geo/queries/${id}`, { method: "DELETE" });
      router.push("/dashboard/ai-search");
    } catch (e) {
      setRemoving(false);
      setError(e instanceof Error ? e.message : "The question was not removed.");
    }
  };

  if (loading && !query) return <Spinner />;
  if (loadError || !query) return <p className="text-sm text-bad">{loadError ?? "Not found"}</p>;

  const check = query.latestCheck;

  const ask = () =>
    launchTask({
      title: `AI search: ${query.text}`,
      endpoint: "/api/agent/ask-geo",
      emptyHint: "Ask why the page does not fully answer this question, or plan what the page should add.",
      draft: { question: `"${query.text}" (id ${query.id})` },
      onWrote: () => void refresh(),
    });

  return (
    <PageEnter>
      <Link href="/dashboard/ai-search" className="mb-3 inline-flex items-center gap-1.5 text-sm text-sub hover:text-ink">
        <ArrowLeft size={14} /> AI search
      </Link>
      <PageHeader
        title={query.text}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {check?.status === "done" && <PrimaryAction check={check} />}
            <Button variant="outline" onClick={() => void startCheck(false)} disabled={running || checking}>
              <RotateCw size={13} /> {check ? "Check again" : "Check now"}
            </Button>
            <Button variant="outline" className="hover:text-bad" onClick={() => setRemoving(true)}>
              <Trash2 size={13} /> Stop tracking
            </Button>
            <IconButton
              title="Ask Meelu about this question"
              aria-label="Ask Meelu about this question"
              className="h-9 w-9 border border-accent/30 bg-accent-soft text-accent hover:bg-accent-soft hover:text-accent"
              onClick={ask}
            >
              <Sparkles size={16} />
            </IconButton>
          </div>
        }
      />

      {error && (
        <p className="mb-4 text-sm text-bad">
          {error} {noCredits && <UpgradeLink credits />}
        </p>
      )}

      <PagePicker pageUrl={query.pageUrl} disabled={running || checking} onPick={pickPage} />

      <div className="max-w-3xl">
        {!check ? (
          <p className="text-sm text-sub">
            This question has not been checked yet. A check finds your closest pages and judges whether they answer
            it, then asks ChatGPT, Claude and Google&apos;s AI Overview the same question.
          </p>
        ) : running ? (
          <CheckProgress progress={check.progress} />
        ) : check.status === "error" ? (
          <p className="text-sm text-bad">{check.error ?? "The check failed."}</p>
        ) : check.status === "stopped" ? (
          <p className="text-sm text-sub">The check stopped before it finished.</p>
        ) : (
          <CheckBody check={check} />
        )}
      </div>

      <ConfirmDelete
        open={removing}
        onClose={() => setRemoving(false)}
        onConfirm={stopTracking}
        what="this question and its checks"
      />
    </PageEnter>
  );
}
