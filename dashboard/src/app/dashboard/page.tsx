"use client";

import { useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowRight, LineChart } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Spinner } from "@/components/ui";
import { Chip, MeeluAvatar, useAskMeelu } from "@/components/page";
import { HealthRing } from "@/components/health-ring";
import { SuggestionCard, type SuggestionOutcome } from "@/components/suggestion-card";
import { useSiteSuggestions, type SiteSuggestion } from "@/components/suggestions";
import {
  INSIGHT_KIND_LABEL,
  INSIGHT_KIND_STYLE,
  discussInsightMessage,
  useInsights,
  type Insight,
} from "@/components/insights";
import {
  NEED_LABEL,
  useAgentRuns,
  useSiteDesks,
  type AgentNeed,
  type AgentRun,
  type SiteDesk,
} from "@/components/agents";
import { CONNECTIONS_HREF, DESK_LABEL, type DeskId } from "@/components/desks";
import { useSiteHealth } from "@/components/site-health";
import { useApi, useCurrentSite } from "@/lib/use-api";
import { useDraftText } from "@/lib/draft-text";
import { compact, pctChange, signedPct } from "@/lib/numbers";
import { cn, formatRelative } from "@/lib/utils";
import type { SiteProfile } from "@/lib/types";
import type { PromptChip } from "@/features/prompt-chips/lib";

const HOME_ACTION = "ask-overview";
const WINDOW_MS = 2 * 60 * 1000;

const STARTERS: PromptChip[] = [
  { label: "What should I do this week?", prompt: "Look at my open suggestions and data. What should I do this week, and why?" },
  { label: "Write a blog post", prompt: "Help me pick a topic worth a new page on my site, then draft it with me." },
  { label: "How am I doing vs a competitor?", prompt: "How is my site doing against my competitors in Google search?" },
];

interface SearchSeries {
  hasData: boolean;
  current?: { clicks: number };
  previous?: { clicks: number };
}

interface TrafficOverview {
  hasData: boolean;
  totals: { current: { users: number }; previous: { users: number } };
}

interface BacklinkSummary {
  linkingSites: number;
  fetchedAt?: string | null;
}

function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
}

function within(iso: string | null, run: AgentRun): boolean {
  if (!iso) return false;
  const t = new Date(iso).getTime();
  const start = new Date(run.startedAt ?? run.createdAt).getTime() - WINDOW_MS;
  const end = new Date(run.finishedAt ?? Date.now()).getTime() + WINDOW_MS;
  return t >= start && t <= end;
}

function nextRun(finishedAt: string | null | undefined, everyDays: number): string {
  if (!finishedAt) return "first run soon";
  const next = new Date(new Date(finishedAt).getTime() + everyDays * 86_400_000);
  const days = Math.ceil((next.getTime() - Date.now()) / 86_400_000);
  if (days <= 0) return "next run soon";
  if (days < 7) return `next ${next.toLocaleDateString("en-US", { weekday: "short" })}`;
  return `next ${next.toLocaleDateString("en-US", { month: "short", day: "numeric" })}`;
}

export default function HomePage() {
  const { data: site, loading } = useApi<SiteProfile | null>("/api/v1/site");

  if (loading) {
    return (
      <PageEnter>
        <Spinner />
      </PageEnter>
    );
  }
  if (!site) {
    return (
      <PageEnter>
        <div className="mx-auto max-w-xl py-16 text-center">
          <h1 className="font-display text-3xl font-bold text-ink">Good to see you</h1>
          <p className="mt-3 text-sm text-sub">
            Add a website from the picker at the top of the sidebar. Meelu reads it straight away, and your agents start
            bringing suggestions here.
          </p>
        </div>
      </PageEnter>
    );
  }
  return <Home site={site} />;
}

function Home({ site }: { site: SiteProfile }) {
  const sugg = useSiteSuggestions();
  const runs = useAgentRuns(30);
  const desks = useSiteDesks();
  const insights = useInsights();
  const [outcomes, setOutcomes] = useState<Record<string, SuggestionOutcome>>({});
  const [kept, setKept] = useState<Record<string, SiteSuggestion>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [actError, setActError] = useState<string | null>(null);

  const remember = (s: SiteSuggestion, outcome: SuggestionOutcome) => {
    setKept((prev) => ({ ...prev, [s.key]: s }));
    setOutcomes((prev) => ({ ...prev, [s.key]: outcome }));
  };

  const act = async (s: SiteSuggestion, outcome: SuggestionOutcome) => {
    setBusy(s.key);
    setActError(null);
    try {
      if (outcome === "working") await sugg.fixNow(s);
      else await sugg.discard(s);
      remember(s, outcome);
      void sugg.refresh();
    } catch (e) {
      setActError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(null);
    }
  };

  const shown = useMemo(() => {
    const open = sugg.suggestions;
    const extra = Object.values(kept).filter((k) => !open.some((s) => s.key === k.key));
    return [...open, ...extra];
  }, [sugg.suggestions, kept]);

  const thread = useMemo(() => {
    const all = (runs.data ?? []).filter((r) => r.status === "done" || r.status === "running");
    const used = new Set<string>();
    const items = all.slice(0, 15).map((run) => {
      const agent = desks.agents.get(run.agentKey);
      const desk = agent?.desk;
      const suggestions =
        run.status === "done" && desk
          ? shown.filter((s) => s.desk === desk && !used.has(s.key) && within(s.createdAt, run))
          : [];
      suggestions.forEach((s) => used.add(s.key));
      const found =
        run.status === "done"
          ? (insights.data?.data ?? []).filter((i) => i.agentKey === run.agentKey && within(i.createdAt, run))
          : [];
      return { run, name: agent?.name ?? run.agentKey, desk, suggestions, insights: found };
    });
    const loose = shown.filter((s) => !used.has(s.key) && !outcomes[s.key]);
    return { items, loose };
  }, [runs.data, desks.agents, shown, insights.data, outcomes]);

  const lastDone = (runs.data ?? []).find((r) => r.status === "done");
  const waiting = sugg.suggestions.length;

  return (
    <PageEnter>
      <div data-full-bleed className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_320px]">
        <section aria-label="Conversation" className="mx-auto flex w-full min-w-0 max-w-[860px] flex-col">
          <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1 className="font-display text-[30px] font-bold text-ink">{greeting()}</h1>
              <p className="mt-1 text-[15px] text-sub">
                {lastDone?.finishedAt
                  ? `Meelu checked ${site.domain} ${formatRelative(lastDone.finishedAt)}. `
                  : `Meelu is getting to know ${site.domain}. `}
                {waiting > 0 && (
                  <b className="text-ink">
                    {waiting} {waiting === 1 ? "thing needs" : "things need"} your OK.
                  </b>
                )}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link
                href="/dashboard/report"
                className="inline-flex min-h-10 items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2"
              >
                <LineChart size={16} aria-hidden />
                Progress report
              </Link>
              <Link
                href="/dashboard/suggestions"
                className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2"
              >
                See all suggestions
              </Link>
            </div>
          </div>

          <div className="flex flex-1 flex-col gap-[22px]">
            {actError && <p className="text-sm text-bad">{actError}</p>}
            {runs.error && !runs.data && <p className="text-sm text-bad">{runs.error}</p>}
            {runs.loading && !runs.data && <Spinner />}
            {thread.items.length === 0 && !runs.loading && !runs.error && <Welcome />}
            {thread.items.map(({ run, name, desk, suggestions, insights: found }, i) => (
              <RunMessage
                key={run.id}
                run={run}
                name={name}
                desk={desk}
                delay={i}
                insights={found}
                suggestions={suggestions}
                outcomes={outcomes}
                busy={busy}
                onFixNow={(s) => void act(s, "working")}
                onDiscard={(s) => void act(s, "discarded")}
                onOpenChat={sugg.openChat}
              />
            ))}
            {thread.loose.length > 0 && (
              <Said>
                <p className="text-[15px] text-ink">
                  Also waiting for you: {thread.loose.length} more suggestion{thread.loose.length === 1 ? "" : "s"} from
                  earlier runs and chats.{" "}
                  <Link href="/dashboard/suggestions" className="font-semibold text-accent-hi">
                    See them all
                  </Link>
                </p>
              </Said>
            )}
          </div>

          <AskBox domain={site.domain} />
        </section>

        <Rail desks={desks.data} waiting={waiting} highImpact={sugg.highImpact} />
      </div>
    </PageEnter>
  );
}

function Said({ children, title, when, delay = 0 }: { children: React.ReactNode; title?: string; when?: string; delay?: number }) {
  return (
    <div className="rise flex gap-3" style={{ animationDelay: `${Math.min(delay, 6) * 0.08}s` }}>
      <MeeluAvatar />
      <div className="min-w-0 flex-1">
        {title && (
          <div className="mb-1.5 flex flex-wrap items-center gap-2">
            <span className="font-semibold text-ink">{title}</span>
            {when && <span className="text-[13px] text-faint">{when}</span>}
          </div>
        )}
        {children}
      </div>
    </div>
  );
}

function Welcome() {
  return (
    <Said title="Meelu">
      <p className="text-[15px] text-ink">
        Your agents work in the background on the desks you switched on. When one finds something worth your time, it
        shows up here with the evidence, and you decide: Fix now or Discard.
      </p>
      <p className="mt-2 text-sub">
        Nothing has run yet.{" "}
        <Link href="/dashboard/settings" className="font-semibold text-accent-hi">
          Check your desks
        </Link>
      </p>
    </Said>
  );
}

function RunMessage({
  run,
  name,
  desk,
  delay,
  suggestions,
  insights,
  outcomes,
  busy,
  onFixNow,
  onDiscard,
  onOpenChat,
}: {
  run: AgentRun;
  name: string;
  desk?: DeskId;
  delay: number;
  suggestions: SiteSuggestion[];
  insights: Insight[];
  outcomes: Record<string, SuggestionOutcome>;
  busy: string | null;
  onFixNow: (s: SiteSuggestion) => void;
  onDiscard: (s: SiteSuggestion) => void;
  onOpenChat: (s: SiteSuggestion) => void;
}) {
  const ask = useAskMeelu();
  if (run.status === "running") {
    return (
      <Said title={name} when="working now" delay={delay}>
        <span className="inline-flex items-center gap-1.5 text-sub">
          Looking at your site
          <span className="inline-flex gap-0.5">
            {[0, 150, 300].map((d) => (
              <span key={d} className="h-1 w-1 self-end rounded-full bg-faint animate-bounce" style={{ animationDelay: `${d}ms` }} />
            ))}
          </span>
        </span>
      </Said>
    );
  }
  const when = `${formatRelative(run.finishedAt ?? run.createdAt)} · ran on its own`;
  return (
    <Said title={name} when={when} delay={delay}>
      {run.summary && <p className="mb-2.5 text-[15px] text-ink">{run.summary}</p>}
      <div className="flex flex-col gap-3">
        {suggestions.map((s) => (
          <SuggestionCard
            key={s.key}
            suggestion={s}
            outcome={outcomes[s.key]}
            busy={busy === s.key}
            onFixNow={() => onFixNow(s)}
            onDiscard={() => onDiscard(s)}
            onOpenChat={() => onOpenChat(s)}
          />
        ))}
        {insights.map((i) => (
          <div key={i.id} className="rounded-2xl border border-edge bg-panel p-[18px]">
            <div className="mb-2 flex flex-wrap gap-2">
              <Chip className={INSIGHT_KIND_STYLE[i.kind]}>{INSIGHT_KIND_LABEL[i.kind]}</Chip>
            </div>
            <h3 className="mb-1 font-display text-[17px] font-bold text-ink">{i.title}</h3>
            <p className="mb-3 text-sub">{i.body}</p>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() =>
                  ask({
                    askAction: "ask-analytics",
                    askTitle: `Discuss: ${i.title.slice(0, 50)}`,
                    autoStart: discussInsightMessage(i),
                    taskKey: `insight:${i.id}`,
                  })
                }
                className="inline-flex min-h-10 items-center rounded-[10px] border border-edge2 bg-panel px-4 text-sm font-semibold text-ink hover:bg-panel2 cursor-pointer"
              >
                Discuss with Meelu
              </button>
              <Link
                href={`/dashboard/insights?id=${i.id}`}
                className="inline-flex min-h-10 items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2"
              >
                Open in Insights
              </Link>
            </div>
          </div>
        ))}
      </div>
      {!run.summary && suggestions.length === 0 && insights.length === 0 && (
        <p className="text-sub">Finished its check{desk ? ` for ${DESK_LABEL[desk]}` : ""}. Nothing new to show.</p>
      )}
    </Said>
  );
}

function AskBox({ domain }: { domain: string }) {
  const ask = useAskMeelu();
  const site = useCurrentSite();
  const [text, setText] = useDraftText(site ? `home:${site}` : null);

  const start = (prompt: string, label: string) =>
    ask({
      askAction: HOME_ACTION,
      askTitle: label.length > 60 ? `${label.slice(0, 57)}…` : label,
      askChips: STARTERS,
      autoStart: prompt,
    });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const prompt = text.trim();
    if (!prompt) return;
    start(prompt, prompt);
    setText("");
  };

  return (
    <div className="sticky bottom-0 mt-4 bg-gradient-to-t from-bg from-70% to-bg/0 py-6">
      <div className="mb-2.5 flex flex-wrap gap-2">
        {STARTERS.map((c) => (
          <button
            key={c.label}
            type="button"
            onClick={() => start(c.prompt, c.label)}
            className="min-h-9 rounded-full border border-[#c7d2fe] bg-panel px-3.5 text-[13px] font-medium text-[#3730a3] hover:bg-accent-soft cursor-pointer"
          >
            {c.label}
          </button>
        ))}
      </div>
      <form
        onSubmit={submit}
        className="flex gap-2 rounded-2xl border border-edge2 bg-panel py-2 pl-4 pr-2 shadow-[0_8px_24px_rgba(15,23,42,.06)] focus-within:border-accent"
      >
        <label htmlFor="home-ask" className="sr-only">
          Ask Meelu
        </label>
        <input
          id="home-ask"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={`Ask Meelu anything about ${domain}…`}
          className="min-w-0 flex-1 bg-transparent text-[15px] text-ink outline-none placeholder:text-faint"
        />
        <button
          type="submit"
          aria-label="Send"
          disabled={!text.trim()}
          className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-white hover:bg-accent-hi disabled:opacity-40 cursor-pointer"
        >
          <ArrowRight size={18} />
        </button>
      </form>
    </div>
  );
}

function Rail({
  desks,
  waiting,
  highImpact,
}: {
  desks: SiteDesk[] | null;
  waiting: number;
  highImpact: number;
}) {
  const health = useSiteHealth();
  const { data: search } = useApi<SearchSeries>("/api/v1/site/search-data/series?days=28");
  const { data: traffic } = useApi<TrafficOverview>("/api/v1/site/traffic?days=28");
  const { data: backlinks } = useApi<BacklinkSummary>("/api/v1/site/backlinks/summary");

  const clicksDelta =
    search?.current && search.previous ? pctChange(search.current.clicks, search.previous.clicks) : null;
  const usersDelta = traffic?.hasData
    ? pctChange(traffic.totals.current.users, traffic.totals.previous.users)
    : null;

  const tiles = [
    {
      label: "Clicks from Google",
      href: "/dashboard/search",
      value: search?.hasData && search.current ? compact(search.current.clicks) : "—",
      line: search?.hasData === false ? "Connect Search Console" : clicksDelta === null ? "last 28 days" : `${signedPct(clicksDelta)} vs month before`,
      tone: clicksDelta === null ? "text-faint" : clicksDelta >= 0 ? "text-good" : "text-bad",
    },
    {
      label: "Visitors",
      href: "/dashboard/traffic",
      value: traffic?.hasData ? compact(traffic.totals.current.users) : "—",
      line: traffic && !traffic.hasData ? "Connect Analytics" : usersDelta === null ? "last 28 days" : `${signedPct(usersDelta)} vs month before`,
      tone: usersDelta === null ? "text-faint" : usersDelta >= 0 ? "text-good" : "text-bad",
    },
    {
      label: "Sites linking to you",
      href: "/dashboard/backlinks",
      value: backlinks?.fetchedAt ? compact(backlinks.linkingSites) : "—",
      line: backlinks?.fetchedAt ? `checked ${formatRelative(backlinks.fetchedAt)}` : "not checked yet",
      tone: "text-faint",
    },
    {
      label: "Waiting for you",
      href: "/dashboard/suggestions",
      value: String(waiting),
      line: highImpact > 0 ? `${highImpact} high impact` : "suggestions",
      tone: "text-accent-hi",
    },
  ];

  const enabled = (desks ?? []).filter((d) => d.enabled);
  const agents = enabled.flatMap((d) => d.agents.map((a) => ({ ...a, desk: d.desk })));
  const shownAgents = [...agents]
    .sort((a, b) => (b.lastRun?.finishedAt ?? "").localeCompare(a.lastRun?.finishedAt ?? ""))
    .slice(0, 6);

  const missing = new Map<AgentNeed, typeof agents>();
  for (const a of agents) {
    for (const need of a.missing) missing.set(need, [...(missing.get(need) ?? []), a]);
  }
  const waitingTitle = (waiting: typeof agents) => {
    const desks = [...new Set(waiting.map((a) => a.desk))];
    const wholeDesks = desks.filter((d) => agents.filter((a) => a.desk === d).every((a) => waiting.includes(a)));
    if (wholeDesks.length === desks.length) return `${desks.map((d) => DESK_LABEL[d]).join(" and ")} is waiting`;
    const names = waiting.map((a) => a.name);
    return `${names.join(", ")} ${names.length === 1 ? "is" : "are"} waiting`;
  };
  const stillRunning = (waiting: typeof agents) =>
    [...new Set(waiting.map((a) => a.desk))]
      .filter((d) => agents.some((a) => a.desk === d && !waiting.includes(a)))
      .map((d) => DESK_LABEL[d]);

  return (
    <aside
      aria-label="Site at a glance"
      className="flex flex-col gap-6 rounded-2xl border border-edge bg-panel p-6 xl:self-start xl:sticky xl:top-8"
    >
      <div className="flex items-center gap-[18px]">
        <HealthRing score={health.score} />
        <div>
          <div className="text-base font-bold text-ink">Site health</div>
          <div className="text-[13px] font-semibold text-sub">
            {health.checked
              ? `${health.problems} problem${health.problems === 1 ? "" : "s"} open${health.serious ? `, ${health.serious} serious` : ""}`
              : "Not checked yet"}
          </div>
          <Link href="/dashboard/site-health" className="text-[13px] font-semibold text-accent-hi">
            See what&apos;s left
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2.5">
        {tiles.map((t) => (
          <Link key={t.label} href={t.href} className="rounded-2xl border border-edge bg-panel p-3.5 text-ink hover:border-accent/40">
            <div className="text-xs text-faint">{t.label}</div>
            <div className="font-display text-[22px] font-bold">{t.value}</div>
            <div className={cn("text-xs font-semibold", t.tone)}>{t.line}</div>
          </Link>
        ))}
      </div>

      <div>
        <div className="mb-2.5 flex items-baseline justify-between">
          <h2 className="font-display text-base font-bold text-ink">Your agents</h2>
          <Link href="/dashboard/settings" className="text-[13px] font-semibold text-accent-hi">
            Manage
          </Link>
        </div>
        {shownAgents.length === 0 ? (
          <p className="text-[13px] text-faint">No desks switched on yet.</p>
        ) : (
          <div className="flex flex-col gap-3">
            {shownAgents.map((a) => {
              const status = a.lastRun?.status;
              const running = status === "running" || status === "queued";
              const failed = status === "failed";
              const skipped = status === "skipped";
              return (
                <div key={a.key} className="flex items-start gap-2.5">
                  <span
                    className={cn("mt-[7px] h-2 w-2 shrink-0 rounded-full", running && "animate-pulse")}
                    style={{
                      background: running ? "#4f46e5" : failed ? "#ef4444" : skipped || !status ? "#cbd5e1" : "#10b981",
                    }}
                    aria-hidden
                  />
                  <div className="min-w-0">
                    <div className="font-semibold text-ink">{a.name}</div>
                    <div className={cn("text-[13px]", running ? "text-accent-hi" : "text-faint")}>
                      {running
                        ? "Working now…"
                        : a.missing.length > 0
                          ? `Needs ${a.missing.map((m) => NEED_LABEL[m]).join(" and ")}`
                          : `${a.lastRun?.finishedAt ? `${formatRelative(a.lastRun.finishedAt)} · ` : ""}${nextRun(a.lastRun?.finishedAt, a.everyDays)}`}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {[...missing.entries()].map(([need, waiting]) => (
        <div key={need} className="rounded-[14px] border border-dashed border-[#f59e0b] bg-[#fffbeb] p-4">
          <div className="mb-1 font-bold text-ink">{waitingTitle(waiting)}</div>
          <p className="mb-3 text-[13px] text-[#78350f]">
            {need === "competitors"
              ? `Add the competitors you want to watch and ${waiting.length === 1 ? "it starts" : "these start"} comparing your site with theirs.`
              : `Connect ${NEED_LABEL[need]} and ${waiting.length === 1 ? "it starts" : "they start"} working.`}
            {stillRunning(waiting).length > 0 &&
              ` The other ${stillRunning(waiting).join(" and ")} agents keep running without it.`}
          </p>
          <Link
            href={need === "competitors" ? "/dashboard/competitors" : CONNECTIONS_HREF}
            className="inline-flex min-h-9 items-center rounded-[10px] bg-warn px-4 text-sm font-semibold text-white hover:opacity-90"
          >
            {need === "competitors" ? "Add competitors" : `Connect ${NEED_LABEL[need]}`}
          </Link>
        </div>
      ))}
    </aside>
  );
}
