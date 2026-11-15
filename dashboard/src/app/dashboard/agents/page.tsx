"use client";

import { useMemo } from "react";
import Link from "next/link";
import { PageEnter } from "@/components/animate";
import { Page } from "@/components/page";
import { useSiteDesks } from "@/components/agents";
import { usePlan } from "@/features/plan/plan";
import { RunHistory } from "@/features/agent-runs/run-history";
import { useAgentTasks } from "../agent-tasks";

export default function AgentActivityPage() {
  const { free } = usePlan();
  const { openRun } = useAgentTasks();
  const desks = useSiteDesks();
  const deskOptions = useMemo(
    () => (desks.data ?? []).filter((d) => d.agents.length > 0).map((d) => d.desk),
    [desks.data],
  );

  return (
    <PageEnter>
      <Page
        title="Agent activity"
        subtitle="Every run your agents made on this website, newest first. Open a run to see what the agent looked at and what it found."
        actions={
          <Link href="/dashboard/settings?tab=desks" className="text-[13px] font-semibold text-accent-hi">
            Choose which agents run
          </Link>
        }
      >
        <RunHistory
          listPath="/api/v1/site/agent-runs"
          summaryPath="/api/v1/site/agent-runs/summary"
          agents={desks.agents}
          desks={deskOptions}
          onOpen={(r) => openRun(r.id)}
          emptyTitle="Your agents have not run yet"
          emptyHint={
            free
              ? "On the Free plan, the site check runs on its own after each page check, and every run shows up here. The other agents run on a paid plan."
              : "Each agent runs on its own schedule, and every run will show up here with what it found."
          }
        />
      </Page>
    </PageEnter>
  );
}
