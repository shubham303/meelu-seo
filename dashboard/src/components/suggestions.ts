"use client";

import { useCallback, useMemo } from "react";
import { api, usePagedApi, useApi } from "@/lib/use-api";
import { useAgentTasks, type AgentTaskInit } from "@/app/dashboard/agent-tasks";
import type { LinkSuggestion, PillarSuggestion, SiteIssueGroup } from "@/lib/types";
import { usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";
import { DESK_ASK_ACTION, DESK_LABEL, type DeskId } from "./desks";

export type SuggestionDesk = Extract<
  DeskId,
  "seo" | "technical-seo" | "internal-links" | "backlinks" | "local-seo"
>;

export type SuggestionType = "fix" | "write" | "improve" | "link";

export type SuggestionImpact = "High" | "Medium" | "Low";

type SuggestionSource = "seo" | "local" | "link" | "pillar" | "prospect" | "issue";

interface SuggestionFact {
  value: string;
  label: string;
}

interface SuggestionQuote {
  label: string;
  text: string;
}

interface SuggestionRoute {
  from: string;
  to: string;
}

export interface SiteSuggestion {
  key: string;
  desk: SuggestionDesk;
  source: SuggestionSource;
  id: string;
  kind: string;
  type: SuggestionType;
  title: string;
  why: string;
  body: string | null;
  quote?: SuggestionQuote | null;
  route?: SuggestionRoute | null;
  facts: SuggestionFact[];
  priority: string;
  impact: SuggestionImpact;
  pages: string[];
  state: string;
  createdAt: string | null;
  ticketUrl: string | null;
}

export const SUGGESTION_DESKS: SuggestionDesk[] = [
  "seo",
  "technical-seo",
  "internal-links",
  "backlinks",
  "local-seo",
];

export const TYPE_LABEL: Record<SuggestionType, string> = {
  fix: "Fix a problem",
  write: "Write something",
  improve: "Improve a page",
  link: "Get a link",
};

export const TYPE_STYLE: Record<SuggestionType, string> = {
  fix: "bg-[#fef2f2] text-bad",
  write: "bg-accent-soft text-accent-hi",
  improve: "bg-[#ecfdf5] text-good",
  link: "bg-[#fffbeb] text-warn",
};

export const IMPACT_STYLE: Record<SuggestionImpact, string> = {
  High: "bg-[#fef2f2] text-bad",
  Medium: "bg-[#fffbeb] text-warn",
  Low: "bg-panel2 text-sub",
};

export const FIX_NOW_NEXT: Record<SuggestionType, string> = {
  fix: "Meelu checks that the problem is still there and writes simple steps for the person who edits your site. It asks you before it saves or sends anything.",
  write: "Meelu studies the pages that rank now and what your site already says. Then it drafts the page with you in Content, and you publish it.",
  improve: "Meelu reads the page and the data behind this suggestion, then shows you what it wants to change. Nothing changes until you approve it.",
  link: "Meelu looks at the site, finds the person to contact and drafts a short message. You read it and decide whether to send it.",
};

interface SeoSuggestionRow {
  id: string;
  title: string;
  suggestion: string;
  evidence: string;
  urls: string[];
  keyword?: string | null;
  priority: string;
  state: string;
  kind?: string;
  facts?: SuggestionFact[];
  createdAt: string;
  ticketUrl?: string | null;
}

interface LocalSuggestionRow extends SeoSuggestionRow {
  area: string;
}

interface ProspectRow {
  id: string;
  domain: string;
  pageUrl?: string | null;
  note?: string | null;
  dismissed: boolean;
  createdAt: string;
}

interface AuditSummary {
  run: { createdAt: string; finishedAt?: string | null };
}

const PAGE = "page_size=100";

const PATHS = {
  seo: `/api/v1/site/seo/suggestions?state=open&${PAGE}`,
  local: `/api/v1/local-seo/suggestions?state=open&${PAGE}`,
  link: `/api/v1/site/structure/link-suggestions?state=review_approved&${PAGE}`,
  pillar: `/api/v1/site/structure/pillar-suggestions?state=review_approved&${PAGE}`,
  prospect: `/api/v1/site/backlinks/prospects?dismissed=false&${PAGE}`,
  issue: "/api/v1/site/technical-seo/groups?state=open",
  audit: "/api/v1/site/technical-seo/summary",
};

export function pathOf(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname + u.search || "/";
  } catch {
    return url;
  }
}

function impactOf(priority: string): SuggestionImpact {
  if (priority === "p0" || priority === "p1") return "High";
  if (priority === "p3") return "Low";
  return "Medium";
}

function seoType(kind: string | undefined): SuggestionType {
  return kind === "new_page" || kind === "content_plan" ? "write" : "improve";
}

function fromSeo(r: SeoSuggestionRow): SiteSuggestion {
  const facts = r.facts ?? [];
  return {
    key: `seo:${r.id}`,
    desk: "seo",
    source: "seo",
    id: r.id,
    kind: r.kind ?? "other",
    type: seoType(r.kind),
    title: r.title,
    why: r.evidence,
    body: r.suggestion,
    facts: facts.length > 0 ? facts : r.keyword ? [{ value: r.keyword, label: "search" }] : [],
    priority: r.priority,
    impact: impactOf(r.priority),
    pages: r.urls,
    state: r.state,
    createdAt: r.createdAt,
    ticketUrl: r.ticketUrl ?? null,
  };
}

function fromLocal(r: LocalSuggestionRow): SiteSuggestion {
  return {
    key: `local:${r.id}`,
    desk: "local-seo",
    source: "local",
    id: r.id,
    kind: r.kind ?? "other",
    type: "improve",
    title: r.title,
    why: r.evidence,
    body: r.suggestion,
    facts: r.facts ?? [],
    priority: r.priority,
    impact: impactOf(r.priority),
    pages: r.urls,
    state: r.state,
    createdAt: r.createdAt,
    ticketUrl: null,
  };
}

const QUOTE_CHARS = 600;

function excerpt(text: string | null | undefined): string | null {
  const clean = text?.trim();
  if (!clean) return null;
  return clean.length > QUOTE_CHARS ? `${clean.slice(0, QUOTE_CHARS).trimEnd()}…` : clean;
}

function linkQuote(r: LinkSuggestion): SuggestionQuote | null {
  if (r.action === "delete") {
    const text = excerpt(r.linkContext);
    return text ? { label: "Where the link is", text } : null;
  }
  const text = excerpt(r.fromChunkText);
  return text ? { label: "Where the link would go", text } : null;
}

function fromLink(r: LinkSuggestion): SiteSuggestion {
  const from = r.fromUrl ? pathOf(r.fromUrl) : "a page";
  const to = r.toUrl ? pathOf(r.toUrl) : "another page";
  const adding = r.action === "create";
  const facts: SuggestionFact[] = [];
  if (r.anchor) facts.push({ value: `"${r.anchor}"`, label: "link text" });
  return {
    key: `link:${r.id}`,
    desk: "internal-links",
    source: "link",
    id: r.id,
    kind: r.action,
    type: "improve",
    title: r.title || (adding ? `Add a link from ${from} to ${to}` : `Remove a link from ${from} to ${to}`),
    why: r.suggestion,
    body: null,
    quote: linkQuote(r),
    route: r.fromUrl && r.toUrl ? { from: r.fromUrl, to: r.toUrl } : null,
    facts,
    priority: "p2",
    impact: "Medium",
    pages: [r.fromUrl, r.toUrl].filter((u): u is string => Boolean(u)),
    state: r.state,
    createdAt: r.createdAt,
    ticketUrl: r.ticketUrl ?? null,
  };
}

function fromPillar(r: PillarSuggestion): SiteSuggestion {
  const creating = r.action === "create";
  return {
    key: `pillar:${r.id}`,
    desk: "internal-links",
    source: "pillar",
    id: r.id,
    kind: r.action,
    type: creating ? "write" : "improve",
    title: creating
      ? `Write one main page about "${r.topic}"`
      : `Make ${r.coveringUrl ? pathOf(r.coveringUrl) : "one page"} the main page about "${r.topic}"`,
    why: r.suggestion,
    body: null,
    facts: [{ value: String(r.members.length), label: "pages on this topic" }],
    priority: "p2",
    impact: "Medium",
    pages: r.members.map((m) => m.url),
    state: r.state,
    createdAt: r.createdAt,
    ticketUrl: null,
  };
}

function fromProspect(r: ProspectRow): SiteSuggestion {
  return {
    key: `prospect:${r.id}`,
    desk: "backlinks",
    source: "prospect",
    id: r.id,
    kind: "prospect",
    type: "link",
    title: `Get a link from ${r.domain}`,
    why: r.note ?? `${r.domain} could link to your site.`,
    body: null,
    facts: [],
    priority: "p2",
    impact: "Medium",
    pages: r.pageUrl ? [r.pageUrl] : [],
    state: "open",
    createdAt: r.createdAt,
    ticketUrl: null,
  };
}

function fromIssue(g: SiteIssueGroup, auditedAt: string | null): SiteSuggestion {
  const id = `${g.scope}:${g.kind}`;
  const facts: SuggestionFact[] =
    g.scope === "site"
      ? [{ value: "Whole site", label: "affected" }]
      : [{ value: g.pages.toLocaleString(), label: g.pages === 1 ? "page" : "pages" }];
  return {
    key: `issue:${id}`,
    desk: "technical-seo",
    source: "issue",
    id,
    kind: g.kind,
    type: "fix",
    title: g.title,
    why: g.issue,
    body: null,
    facts,
    priority: g.severity,
    impact: impactOf(g.severity),
    pages: g.examples,
    state: g.state,
    createdAt: auditedAt,
    ticketUrl: g.ticketUrl ?? null,
  };
}

const IMPACT_RANK: Record<SuggestionImpact, number> = { High: 0, Medium: 1, Low: 2 };

function fixNowMessage(s: SiteSuggestion): string {
  const lines = [
    `Work on this suggestion from the ${DESK_LABEL[s.desk]} desk: "${s.title}".`,
    "",
    `Why it was suggested: ${s.why}`,
  ];
  if (s.body) lines.push(`What it proposes: ${s.body}`);
  if (s.quote) lines.push(`${s.quote.label}: ${s.quote.text}`);
  if (s.facts.length > 0) lines.push(`Evidence: ${s.facts.map((f) => `${f.value} ${f.label}`).join("; ")}`);
  if (s.pages.length > 0) lines.push(`Pages: ${s.pages.slice(0, 20).join(", ")}`);
  lines.push(
    "",
    "First check it still holds against the current data, then do the work. Ask me before any change is saved or sent.",
  );
  return lines.join("\n");
}

function fixNowTask(s: SiteSuggestion): AgentTaskInit {
  return {
    key: `suggestion:${s.key}`,
    title: s.title.length > 60 ? `${s.title.slice(0, 57)}…` : s.title,
    endpoint: `/api/agent/${DESK_ASK_ACTION[s.desk]}`,
    emptyHint: "Meelu is looking at this suggestion.",
    draft: {},
    autoStart: fixNowMessage(s),
  };
}

export function canRaiseTicket(s: SiteSuggestion): boolean {
  return s.source === "issue" || s.source === "link" || s.source === "seo";
}

const TICKET_STEPS = [
  "Before you write anything, load the Issues desk and check whether this website has GitHub, Linear or Jira connected.",
  "If nothing is connected, tell me to connect one in Settings, under Connections, and stop there.",
  "If one is connected, write the ticket for a developer. Say what is wrong, which pages it affects, why it matters and the smallest change that fixes it. Show me the ticket and the project you plan to put it in, and create it only after I say yes.",
];

function issueKind(s: SiteSuggestion): string {
  return s.id.split(":").slice(1).join(":");
}

function ticketMessage(s: SiteSuggestion): string {
  const lines = [
    `Raise a ticket for this suggestion from the ${DESK_LABEL[s.desk]} desk: "${s.title}".`,
    "",
    `Why it was suggested: ${s.why}`,
  ];
  if (s.body) lines.push(`What it proposes: ${s.body}`);
  if (s.quote) lines.push(`${s.quote.label}: ${s.quote.text}`);
  if (s.facts.length > 0) lines.push(`Evidence: ${s.facts.map((f) => `${f.value} ${f.label}`).join("; ")}`);
  if (s.pages.length > 0) lines.push(`Pages: ${s.pages.slice(0, 20).join(", ")}`);
  lines.push("", ...TICKET_STEPS);
  lines.push(
    s.source === "issue"
      ? `Once the ticket exists, save its link with save_issue_ticket and the kind "${issueKind(s)}".`
      : s.source === "seo"
        ? `Once the ticket exists, save its link with update_seo_suggestion, setting ticket_url on the suggestion id ${s.id}.`
        : `Once the ticket exists, save its link with save_link_ticket and the suggestion id ${s.id}.`,
  );
  return lines.join("\n");
}

function ticketsMessage(list: SiteSuggestion[]): string {
  const lines = [
    `Raise one ticket for each of these ${list.length} technical SEO problems on my website.`,
    "",
  ];
  list.forEach((s, i) => {
    lines.push(`${i + 1}. ${s.title} (kind "${issueKind(s)}")`);
    lines.push(`   ${s.why}`);
    if (s.pages.length > 0) lines.push(`   Example pages: ${s.pages.slice(0, 5).join(", ")}`);
  });
  lines.push(
    "",
    ...TICKET_STEPS,
    "Make one ticket per problem type, and show me all of them together before you create any.",
    "Once each ticket exists, save its link with save_issue_ticket and that problem's kind.",
  );
  return lines.join("\n");
}

const TICKET_TOOLS = ["save_issue_ticket", "save_link_ticket", "update_seo_suggestion"];

function ticketTask(s: SiteSuggestion, onSaved: () => void): AgentTaskInit {
  return {
    key: `ticket:${s.key}`,
    title: `Ticket: ${s.title.length > 52 ? `${s.title.slice(0, 49)}…` : s.title}`,
    endpoint: `/api/agent/${DESK_ASK_ACTION[s.desk]}`,
    emptyHint: "Meelu is checking your issue tracker.",
    draft: {},
    autoStart: ticketMessage(s),
    onWrote: (tool) => {
      if (TICKET_TOOLS.some((t) => tool.endsWith(t))) onSaved();
    },
  };
}

function ticketsTask(list: SiteSuggestion[], onSaved: () => void): AgentTaskInit {
  return {
    title: `Tickets for ${list.length} problem${list.length === 1 ? "" : "s"}`,
    endpoint: `/api/agent/${DESK_ASK_ACTION["technical-seo"]}`,
    emptyHint: "Meelu is checking your issue tracker.",
    draft: {},
    autoStart: ticketsMessage(list),
    onWrote: (tool) => {
      if (TICKET_TOOLS.some((t) => tool.endsWith(t))) onSaved();
    },
  };
}

async function approveSuggestion(s: SiteSuggestion): Promise<void> {
  if (s.source === "seo") {
    await api(`/api/v1/site/seo/suggestions/${s.id}`, { method: "PATCH", body: { state: "approved" } });
  } else if (s.source === "local") {
    await api(`/api/v1/local-seo/suggestions/${s.id}`, { method: "PATCH", body: { state: "approved" } });
  }
}

function issuePath(s: SiteSuggestion): { path: string; kind: string } {
  const [scope, ...rest] = s.id.split(":");
  return {
    path: scope === "site" ? "/api/v1/site/technical-seo/issues" : "/api/v1/site/technical-seo/page-issues",
    kind: rest.join(":"),
  };
}

async function setSuggestionState(s: SiteSuggestion, discarded: boolean): Promise<void> {
  switch (s.source) {
    case "seo":
      await api(`/api/v1/site/seo/suggestions/${s.id}`, {
        method: "PATCH",
        body: { state: discarded ? "rejected" : "open" },
      });
      return;
    case "local":
      await api(`/api/v1/local-seo/suggestions/${s.id}`, {
        method: "PATCH",
        body: { state: discarded ? "rejected" : "open" },
      });
      return;
    case "link":
      await api(`/api/v1/site/structure/link-suggestions/${s.id}`, {
        method: "PATCH",
        body: { state: discarded ? "user_rejected" : "review_approved" },
      });
      return;
    case "pillar":
      await api(`/api/v1/site/structure/pillar-suggestions/${s.id}`, {
        method: "PATCH",
        body: { state: discarded ? "user_rejected" : "review_approved" },
      });
      return;
    case "prospect":
      await api(`/api/v1/site/backlinks/prospects/${s.id}`, {
        method: "PATCH",
        body: { dismissed: discarded },
      });
      return;
    case "issue": {
      const { path, kind } = issuePath(s);
      await api(path, { method: "PATCH", body: { kind, state: discarded ? "rejected" : "open" } });
      return;
    }
  }
}

function discardSuggestion(s: SiteSuggestion): Promise<void> {
  return setSuggestionState(s, true);
}

function restoreSuggestion(s: SiteSuggestion): Promise<void> {
  return setSuggestionState(s, false);
}

export function useSiteSuggestions() {
  const { hasDesk, canAsk } = usePlan();
  const on = {
    seo: hasDesk("seo"),
    local: hasDesk("local-seo"),
    links: hasDesk("internal-links"),
    prospect: hasDesk("backlinks"),
    issue: hasDesk("technical-seo"),
  };
  const seo = usePagedApi<SeoSuggestionRow>(on.seo ? PATHS.seo : null);
  const local = usePagedApi<LocalSuggestionRow>(on.local ? PATHS.local : null);
  const link = usePagedApi<LinkSuggestion>(on.links ? PATHS.link : null);
  const pillar = usePagedApi<PillarSuggestion>(on.links ? PATHS.pillar : null);
  const prospect = usePagedApi<ProspectRow>(on.prospect ? PATHS.prospect : null);
  const issue = useApi<SiteIssueGroup[]>(on.issue ? PATHS.issue : null);
  const audit = useApi<AuditSummary>(on.issue ? PATHS.audit : null);
  const { launchTask, openTask, findTask } = useAgentTasks();

  const auditedAt = audit.data?.run.finishedAt ?? audit.data?.run.createdAt ?? null;

  const suggestions = useMemo(() => {
    const all: SiteSuggestion[] = [
      ...(seo.data?.data ?? []).map(fromSeo),
      ...(local.data?.data ?? []).map(fromLocal),
      ...(link.data?.data ?? []).map(fromLink),
      ...(pillar.data?.data ?? []).map(fromPillar),
      ...(prospect.data?.data ?? []).map(fromProspect),
      ...(issue.data ?? []).map((g) => fromIssue(g, auditedAt)),
    ];
    return all.sort((a, b) => {
      const byImpact = IMPACT_RANK[a.impact] - IMPACT_RANK[b.impact];
      if (byImpact !== 0) return byImpact;
      return (b.createdAt ?? "").localeCompare(a.createdAt ?? "");
    });
  }, [seo.data, local.data, link.data, pillar.data, prospect.data, issue.data, auditedAt]);

  const loading =
    seo.loading || local.loading || link.loading || pillar.loading || prospect.loading || issue.loading;
  const sources = [
    on.seo && seo,
    on.local && local,
    on.links && link,
    on.links && pillar,
    on.prospect && prospect,
  ].filter((r) => r !== false);
  const error = sources.length > 0 && sources.every((r) => r.error) ? sources[0].error : null;

  const refreshSeo = seo.refresh;
  const refreshLocal = local.refresh;
  const refreshLink = link.refresh;
  const refreshPillar = pillar.refresh;
  const refreshProspect = prospect.refresh;
  const refreshIssue = issue.refresh;
  const refresh = useCallback(
    () =>
      Promise.all([
        refreshSeo(),
        refreshLocal(),
        refreshLink(),
        refreshPillar(),
        refreshProspect(),
        refreshIssue(),
      ]).then(() => undefined),
    [refreshSeo, refreshLocal, refreshLink, refreshPillar, refreshProspect, refreshIssue],
  );

  const fixNow = useCallback(
    async (s: SiteSuggestion): Promise<boolean> => {
      const existing = findTask(`suggestion:${s.key}`);
      if (existing) {
        openTask(existing);
        return true;
      }
      const task = fixNowTask(s);
      if (!canAsk(task.endpoint)) {
        showPaywall();
        return false;
      }
      await approveSuggestion(s).catch(() => {});
      launchTask(task);
      return true;
    },
    [findTask, openTask, launchTask, canAsk],
  );

  const openChat = useCallback(
    (s: SiteSuggestion) => {
      const existing = findTask(`suggestion:${s.key}`);
      if (existing) openTask(existing);
      else launchTask(fixNowTask(s));
    },
    [findTask, openTask, launchTask],
  );

  const raiseTicket = useCallback(
    (s: SiteSuggestion): boolean => {
      const existing = findTask(`ticket:${s.key}`);
      if (existing) {
        openTask(existing);
        return true;
      }
      const task = ticketTask(s, () => void refresh());
      if (!canAsk(task.endpoint) || !hasDesk("issues")) {
        showPaywall();
        return false;
      }
      launchTask(task);
      return true;
    },
    [findTask, openTask, launchTask, canAsk, hasDesk, refresh],
  );

  const raiseTickets = useCallback(
    (list: SiteSuggestion[]): boolean => {
      const open = list.filter((s) => s.source === "issue" && !s.ticketUrl);
      if (open.length === 0) return false;
      const task = ticketsTask(open, () => void refresh());
      if (!canAsk(task.endpoint) || !hasDesk("issues")) {
        showPaywall();
        return false;
      }
      launchTask(task);
      return true;
    },
    [launchTask, canAsk, hasDesk, refresh],
  );

  const discard = useCallback((s: SiteSuggestion) => discardSuggestion(s), []);
  const restore = useCallback((s: SiteSuggestion) => restoreSuggestion(s), []);

  const highImpact = suggestions.filter((s) => s.impact === "High").length;

  return {
    suggestions,
    loading,
    error,
    highImpact,
    auditedAt,
    refresh,
    fixNow,
    openChat,
    raiseTicket,
    raiseTickets,
    discard,
    restore,
  };
}
