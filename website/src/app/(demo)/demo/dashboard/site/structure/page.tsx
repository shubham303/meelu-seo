"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { PageEnter } from "@demo/components/animate";
import { PageHeader, Tabs } from "@demo/components/ui";
import { useApi } from "@demo/lib/use-api";
import { SiteAskButton } from "../site-ask";
import { YourPrompts } from "@demo/features/user-prompts/your-prompts";
import type { SuggestionSummary } from "@demo/lib/types";
import * as chips from "@demo/features/prompt-chips/site";
import { LinkSuggestions } from "./link-suggestions";
import { LinkStrategies } from "./link-strategies";
import { PillarSuggestions } from "./pillar-suggestions";

type SectionKey = "links" | "pillars";

export default function SiteStructurePage() {
  const { data: linkSummary, refresh: refreshLinkSummary } = useApi<SuggestionSummary>(
    "/api/v1/site/structure/link-suggestions/summary",
  );
  const { data: pillarSummary, refresh: refreshPillarSummary } = useApi<SuggestionSummary>(
    "/api/v1/site/structure/pillar-suggestions/summary",
  );
  const [section, setSection] = useState<SectionKey>("links");

  return (
    <PageEnter>
      <Link
        href="/demo/dashboard/site"
        className="mb-3 inline-flex items-center gap-1 text-xs text-sub hover:text-ink"
      >
        <ArrowLeft size={12} /> Site
      </Link>
      <PageHeader
        title="Internal links"
        description="Suggested links between your pages and pillar pages that tie a topic together. Orphans, unreachable and deep pages are on the Site desk."
        actions={
          <SiteAskButton
            title="Find links — Structure"
            hint="Pick a link strategy or write your own. The agent runs it through the link pipeline and the results land in the suggestions."
            suggestions={chips.structure()}
            promptSurface="structure"
          />
        }
      />

      <div className="mt-6">
        <Tabs
          active={section}
          onChange={(k) => setSection(k as SectionKey)}
          tabs={[
            { key: "links", label: "Link suggestions", count: linkSummary?.reviewApproved },
            { key: "pillars", label: "Pillar pages", count: pillarSummary?.reviewApproved },
          ]}
        />
        {section === "links" && (
          <>
            <LinkStrategies title="Find links" strategies={chips.linkStrategies()} />
            <YourPrompts
              surface="structure"
              endpoint="/api/agent/ask-internal-links"
              titlePrefix="Internal links"
              suggestions={chips.structure()}
            />
            <LinkSuggestions summary={linkSummary} refreshSummary={refreshLinkSummary} />
          </>
        )}
        {section === "pillars" && (
          <>
            <LinkStrategies title="Find pillar pages" strategies={chips.pillarStrategies()} />
            <YourPrompts
              surface="structure"
              endpoint="/api/agent/ask-internal-links"
              titlePrefix="Internal links"
              suggestions={chips.structure()}
            />
            <PillarSuggestions summary={pillarSummary} refreshSummary={refreshPillarSummary} />
          </>
        )}
      </div>
    </PageEnter>
  );
}
