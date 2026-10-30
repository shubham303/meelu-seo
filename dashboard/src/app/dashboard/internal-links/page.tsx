"use client";

import { useState } from "react";
import { PageEnter } from "@/components/animate";
import { PageHeader } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import { YourPrompts } from "@/features/user-prompts/your-prompts";
import type { SuggestionSummary } from "@/lib/types";
import * as chips from "@/features/prompt-chips/internal-links";
import { AskButton } from "../ask-button";
import { INTERNAL_LINKS_ASK, LinkStrategies } from "./link-strategies";
import { LinkSuggestions } from "./link-suggestions";
import { PillarSuggestions } from "./pillar-suggestions";

type Section = "links" | "pillars";

export default function InternalLinksPage() {
  const { data: linkSummary, refresh: refreshLinkSummary } = useApi<SuggestionSummary>(
    "/api/v1/site/structure/link-suggestions/summary",
  );
  const { data: pillarSummary, refresh: refreshPillarSummary } = useApi<SuggestionSummary>(
    "/api/v1/site/structure/pillar-suggestions/summary",
  );
  const [section, setSection] = useState<Section>("links");
  const links = section === "links";

  return (
    <PageEnter>
      <PageHeader
        title="Internal links"
        description="Links between your pages, and pillar pages that tie a topic together. Pick a strategy and the agent proposes links; you make the change on the site."
        actions={
          <AskButton
            title="Ask — Internal links"
            endpoint={INTERNAL_LINKS_ASK}
            hint="Pick a link strategy or write your own. The agent runs it through the link pipeline and the results land in the suggestions."
            suggestions={chips.structure()}
            promptSurface="structure"
          />
        }
      />

      <div className="mb-5 flex flex-wrap gap-2">
        {(
          [
            ["links", "Link suggestions", linkSummary?.reviewApproved],
            ["pillars", "Pillar pages", pillarSummary?.reviewApproved],
          ] as const
        ).map(([key, label, count]) => (
          <button
            key={key}
            type="button"
            aria-pressed={section === key}
            onClick={() => setSection(key)}
            className={cn(
              "inline-flex cursor-pointer items-center gap-1.5 rounded-full border px-3 py-1 text-[13px] transition-colors",
              section === key
                ? "border-accent/30 bg-accent-soft text-accent"
                : "border-edge2 text-sub hover:text-ink",
            )}
          >
            {label}
            {count !== undefined && (
              <span className={cn("text-xs", section === key ? "text-accent" : "text-faint")}>{count}</span>
            )}
          </button>
        ))}
      </div>

      <LinkStrategies
        title={links ? "Find links" : "Find pillar pages"}
        strategies={links ? chips.linkStrategies() : chips.pillarStrategies()}
      />
      <YourPrompts
        surface="structure"
        endpoint={INTERNAL_LINKS_ASK}
        titlePrefix="Internal links"
        suggestions={chips.structure()}
      />
      {links ? (
        <LinkSuggestions summary={linkSummary} refreshSummary={refreshLinkSummary} />
      ) : (
        <PillarSuggestions summary={pillarSummary} refreshSummary={refreshPillarSummary} />
      )}
    </PageEnter>
  );
}
