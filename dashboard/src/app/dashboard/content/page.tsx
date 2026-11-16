"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { PageEnter } from "@/components/animate";
import { Chip, Evidence, Page } from "@/components/page";
import { PlainButton, Section } from "@/components/view-tiles";
import { Spinner } from "@/components/ui";
import { pathOf, useSiteSuggestions, type SiteSuggestion } from "@/components/suggestions";
import { api, useApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import { plainChips } from "@/features/prompt-chips/lib";
import type { ContentPieceSlim } from "./types";

const STARTERS = plainChips([
  "What should I write next?",
  "Which page is easiest to improve?",
  "Plan a month of content",
]);

const IMPROVE_KINDS = new Set(["improve_page", "title"]);

const IMPROVE_CTA: Record<string, string> = {
  title: "Rewrite the title",
  improve_page: "Improve it with me",
};

type Outcome = "working" | "skipped";

export default function ContentPage() {
  const router = useRouter();
  const pieces = useApi<ContentPieceSlim[]>("/api/v1/content/pieces?page_size=100");
  const sugg = useSiteSuggestions();
  const [outcomes, setOutcomes] = useState<Record<string, Outcome>>({});
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const seo = sugg.suggestions.filter((s) => s.source === "seo");
  const ideas = seo.filter((s) => s.kind === "new_page");
  const plans = seo.filter((s) => s.kind === "content_plan");
  const improve = seo.filter((s) => IMPROVE_KINDS.has(s.kind));

  const act = async (s: SiteSuggestion, outcome: Outcome) => {
    setError(null);
    try {
      if (outcome === "working") {
        if (!(await sugg.fixNow(s))) return;
      } else await sugg.discard(s);
      setOutcomes((o) => ({ ...o, [s.key]: outcome }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    }
  };

  const createBlank = async () => {
    setCreating(true);
    setError(null);
    try {
      const created = await api<{ id: string }>("/api/v1/content/pieces", {
        method: "POST",
        body: { title: "Untitled page" },
      });
      router.push(`/dashboard/content/${created.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The new page did not start.");
      setCreating(false);
    }
  };

  const drafts = pieces.data ?? [];

  return (
    <PageEnter>
      <Page
        title="Content"
        subtitle="Meelu uses your Google data to suggest pages to write and pages to improve, and you write them together before you publish them yourself."
        askAction="ask-content"
        askTitle="Ask Meelu — Content"
        askChips={STARTERS}
        askHint="Ask what to write next, or tell Meelu what the page is about and it will draft it here."
        actions={
          <PlainButton disabled={creating} onClick={() => void createBlank()} className="min-h-10">
            {creating ? "Starting…" : "New page"}
          </PlainButton>
        }
      >
        {error && <p className="text-sm text-bad">{error}</p>}

        <Section title="Drafts in progress">
          {pieces.loading && !pieces.data ? (
            <Spinner />
          ) : pieces.error && !pieces.data ? (
            <p className="text-sm text-bad">{pieces.error}</p>
          ) : drafts.length === 0 ? (
            <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">
              You have no drafts yet. Pick an idea below, ask Meelu to write a page or click New page to write one
              yourself.
            </div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              {drafts.map((p) => (
                <Link
                  key={p.id}
                  href={`/dashboard/content/${p.id}`}
                  className="flex flex-col gap-1.5 rounded-2xl border border-edge bg-panel p-[18px] transition-colors hover:border-edge2"
                >
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <Chip className="bg-accent-soft text-accent-hi">Draft</Chip>
                    <span className="text-faint">Edited {formatRelative(p.updatedAt)}</span>
                  </div>
                  <div className="font-display text-[16px] font-bold text-ink">{p.title || "Untitled page"}</div>
                  <div className="truncate text-[13px] text-sub">
                    {p.targetKeyword ? `Target search: ${p.targetKeyword}` : "No target search yet"}
                  </div>
                  <div className="text-xs text-faint">
                    {p.wordCount.toLocaleString()} words
                    {p.checks.length > 0 ? ` · ${p.checks.length} thing${p.checks.length === 1 ? "" : "s"} to look at` : ""}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </Section>

        {plans.length > 0 && (
          <Section title="Content plans" aside="Groups of related pages your SEO agents think you can rank for">
            <div className="flex flex-col gap-3">
              {plans.map((s) => (
                <PlanCard
                  key={s.key}
                  s={s}
                  outcome={outcomes[s.key]}
                  onWrite={() => void act(s, "working")}
                  onSkip={() => void act(s, "skipped")}
                  onOpenChat={() => sugg.openChat(s)}
                />
              ))}
            </div>
          </Section>
        )}

        <Section title="Ideas to write" aside="Found by your SEO agents in your search data">
          {sugg.loading && ideas.length === 0 ? (
            <Spinner />
          ) : ideas.length === 0 ? (
            <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">
              There are no new page ideas right now. Your SEO agents look for searches you have no page for and add each one here.
            </div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {ideas.map((s) => (
                <IdeaCard
                  key={s.key}
                  s={s}
                  outcome={outcomes[s.key]}
                  onWrite={() => void act(s, "working")}
                  onSkip={() => void act(s, "skipped")}
                  onOpenChat={() => sugg.openChat(s)}
                />
              ))}
            </div>
          )}
        </Section>

        <Section title="Pages to improve" aside="People see these pages on Google, but they could get more clicks">
          {sugg.loading && improve.length === 0 ? (
            <Spinner />
          ) : improve.length === 0 ? (
            <div className="rounded-2xl border border-edge bg-panel p-5 text-sub">Nothing to improve right now.</div>
          ) : (
            <div className="flex flex-col gap-2">
              {improve.map((s) => {
                const outcome = outcomes[s.key];
                return (
                  <div
                    key={s.key}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-edge bg-panel px-[18px] py-3.5"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="truncate font-semibold text-ink">
                        {s.pages[0] ? pathOf(s.pages[0]) : s.title}
                      </div>
                      <div className="line-clamp-2 text-[13px] text-sub">{s.pages[0] ? s.title : s.why}</div>
                    </div>
                    {outcome === "working" ? (
                      <button type="button" onClick={() => sugg.openChat(s)} className="text-[13px] font-semibold text-accent-hi cursor-pointer">
                        Meelu is on it · open chat
                      </button>
                    ) : outcome === "skipped" ? (
                      <span className="text-[13px] text-faint">Skipped</span>
                    ) : (
                      <div className="flex gap-2">
                        <PlainButton variant="primary" onClick={() => void act(s, "working")}>
                          {IMPROVE_CTA[s.kind] ?? "Improve it with me"}
                        </PlainButton>
                        <PlainButton variant="ghost" onClick={() => void act(s, "skipped")}>
                          Skip
                        </PlainButton>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </Section>
      </Page>
    </PageEnter>
  );
}

function PlanCard({
  s,
  outcome,
  onWrite,
  onSkip,
  onOpenChat,
}: {
  s: SiteSuggestion;
  outcome?: Outcome;
  onWrite: () => void;
  onSkip: () => void;
  onOpenChat: () => void;
}) {
  return (
    <div className="flex flex-col gap-2.5 rounded-2xl border border-edge bg-panel p-[18px]">
      <div className="font-display text-[16px] font-bold text-ink">{s.title}</div>
      {s.body && <div className="whitespace-pre-line text-[14px] text-ink">{s.body}</div>}
      <div className="text-[13px] text-sub">{s.why}</div>
      {s.facts.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {s.facts.slice(0, 6).map((f) => (
            <Evidence key={`${f.value}-${f.label}`} value={f.value} label={f.label} />
          ))}
        </div>
      )}
      {outcome === "working" ? (
        <button type="button" onClick={onOpenChat} className="self-start text-[13px] font-semibold text-accent-hi cursor-pointer">
          Meelu is on it · open chat
        </button>
      ) : outcome === "skipped" ? (
        <span className="text-[13px] text-faint">Skipped</span>
      ) : (
        <div className="flex gap-2">
          <PlainButton variant="primary" onClick={onWrite}>
            Write a piece with me
          </PlainButton>
          <PlainButton variant="ghost" onClick={onSkip}>
            Skip
          </PlainButton>
        </div>
      )}
    </div>
  );
}

function IdeaCard({
  s,
  outcome,
  onWrite,
  onSkip,
  onOpenChat,
}: {
  s: SiteSuggestion;
  outcome?: Outcome;
  onWrite: () => void;
  onSkip: () => void;
  onOpenChat: () => void;
}) {
  return (
    <div className="flex flex-col gap-2 rounded-2xl border border-edge bg-panel p-[18px]">
      <div className="font-display text-[16px] font-bold text-ink">{s.title}</div>
      <div className="text-[14px] text-sub">{s.why}</div>
      {s.facts.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {s.facts.slice(0, 3).map((f) => (
            <Evidence key={`${f.value}-${f.label}`} value={f.value} label={f.label} />
          ))}
        </div>
      )}
      <div className="mt-auto pt-1">
        {outcome === "working" ? (
          <button type="button" onClick={onOpenChat} className="text-[13px] font-semibold text-accent-hi cursor-pointer">
            Meelu is on it · open chat
          </button>
        ) : outcome === "skipped" ? (
          <span className="text-[13px] text-faint">Skipped</span>
        ) : (
          <div className="flex gap-2">
            <PlainButton variant="primary" onClick={onWrite}>
              Write it with me
            </PlainButton>
            <PlainButton variant="ghost" onClick={onSkip}>
              Skip
            </PlainButton>
          </div>
        )}
      </div>
    </div>
  );
}
