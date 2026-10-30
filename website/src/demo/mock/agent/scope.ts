import { MockHttpError } from "../core";

const NOTES = ["save_note", "update_note", "delete_note"];

export interface DeskOffer {
  name: string;
  blurb: string;
  brief: string;
}

export interface AgentScopeResponse {
  action: string;
  writes: string[];
  desk: string;
  createToolName: string | string[] | null;
  global: boolean;
  allowAttachments: boolean;
  limits: Record<string, number>;
  providers: string[];
  localTools: string[];
  silentWrites: string[];
  desks: DeskOffer[];
  systemPrompt: string;
}

interface ScopeDef {
  desk: string;
  writes: string[];
  create?: string;
  global?: boolean;
  attachments?: boolean;
  limits?: Record<string, number>;
  providers?: string[];
  localTools?: string[];
  silent?: string[];
  prompt: string;
}

const STRUCTURE_WRITES = [
  "start_structure_job",
  "reconcile_structure_suggestions",
  "propose_hierarchy_links",
  "propose_unlinked_mentions",
  "propose_links_from_table",
  "propose_link_removals",
  "screen_link_suggestions",
  "rank_link_suggestions",
  "propose_pillar_pages",
  "screen_pillar_suggestions",
  "rank_pillar_suggestions",
  "finish_structure_job",
  "delete_structure_suggestion",
];

const STANDARD = { maxTurns: 60, maxBudgetUsd: 3 };

export const SCOPES: Record<string, ScopeDef> = {
  plan: {
    desk: "workspace",
    writes: [],
    limits: {},
    prompt: "You plan work across this website's desks. You read; you never write.",
  },
  "ask-technical-seo": {
    desk: "technical-seo",
    writes: ["create_site_issue", "reject_issue", "restore_issue", "update_issue", "set_page_type", "save_report", "update_report", ...NOTES],
    silent: ["set_page_type"],
    limits: { maxTurns: 80, maxBudgetUsd: 5 },
    prompt: "You answer from the crawl and the technical checks: what each finding costs, which pages it touches, which are cosmetic, and what a fix looks like.",
  },
  "ask-internal-links": {
    desk: "internal-links",
    writes: [...STRUCTURE_WRITES, "set_page_type", ...NOTES],
    silent: ["set_page_type"],
    localTools: ["review_link_suggestions", "review_pillar_suggestions"],
    prompt: "You run internal link and pillar page strategies that end in suggestions the owner reviews.",
  },
  "ask-seo": {
    desk: "seo",
    writes: [
      "add_competitors",
      "remove_competitors",
      "track_keyword_volumes",
      "save_site_market",
      "create_keyword_clusters_from_seeds",
      "create_keyword_clusters_from_search_console",
      "create_keyword_clusters_from_competitors",
      "add_keywords_to_clusters",
      "remove_keywords_from_cluster",
      "delete_keyword_clusters",
      "save_report",
      "update_report",
      ...NOTES,
    ],
    limits: { maxTurns: 40, maxBudgetUsd: 2 },
    providers: ["seo-data"],
    prompt: "You read measured search and traffic data and the saved competitors, and suggest what to target. Every number you quote is measured.",
  },
  "content-draft": {
    desk: "content",
    writes: ["content_update_piece", ...NOTES],
    prompt: "You edit one web page with the owner. Changes land as marked proposals they keep or discard.",
  },
  "content-piece": {
    desk: "content",
    writes: ["content_create_piece", ...NOTES],
    create: "mcp__meelu__content_create_piece",
    prompt: "You plan and write one web page for this website, grounded in its search data and crawled pages, and save it as a draft once the owner agrees.",
  },
  "ask-content": {
    desk: "content",
    writes: ["content_create_piece", "content_update_piece", ...NOTES],
    prompt: "You answer questions about the pieces on the Content desk.",
  },
  "profile-setup": {
    desk: "profile",
    writes: ["save_profile", "clear_profile_fields"],
    create: "mcp__meelu__save_profile",
    global: true,
    limits: {},
    prompt: "You set up the owner's profile: who they are and how they sound. Save only what they confirm.",
  },
  "ask-analytics": {
    desk: "analytics",
    writes: ["save_report", "update_report", ...NOTES],
    attachments: false,
    prompt: "You analyse this website's Search Console, Analytics and page data with the deterministic analytics tools, and save reports when asked.",
  },
  "ask-backlinks": {
    desk: "backlinks",
    writes: ["fetch_backlinks", "dismiss_backlink_opportunities", "remove_backlink_domain", ...NOTES],
    limits: { maxTurns: 40, maxBudgetUsd: 2 },
    prompt: "You read who links to the saved competitors and not to this website, why they link, and which page here deserves the link. You never find contacts or write outreach.",
  },
  "ask-overview": {
    desk: "overview",
    writes: ["save_site_market", ...NOTES],
    prompt: "You answer from the site's pages, crawl, Search Console and Analytics totals and the owner's notes, and load the desk a question belongs to in the same reply.",
  },
  "ask-geo": {
    desk: "geo",
    writes: ["geo_save_queries", "geo_remove_queries", "geo_check_queries", ...NOTES],
    providers: ["seo-data"],
    prompt: "You read the questions tracked for AI search, each check's verdict, the pages judged and what the AI answers cite, and suggest what to do. The SEO desk is always loaded here.",
  },
  "geo-setup": {
    desk: "geo",
    writes: ["geo_save_queries"],
    limits: { maxTurns: 30, maxBudgetUsd: 1.5 },
    providers: ["seo-data"],
    prompt: "You propose questions this website should track in AI search, grounded in its pages and search data, and save them once the owner agrees.",
  },
};

const DESK_BLURBS: Record<string, string> = {
  profile: "The business profile record — who the user is, what they sell, voice and positioning; save or clear its fields.",
  site: "The website record and site-wide technical issues — record one the audit missed, reject or restore one.",
  seo: "Search Console, Analytics and the saved SEO lists — find and curate competitors and backlink opportunities.",
  pages: "The crawled page corpus — search pages by text or crawl facts.",
  "technical-seo": "The technical audit — open issues, turn-downs, reject or restore findings.",
  content: "Web pages written for the site — create and revise pieces with their title, H1, meta description, slug and target keyword.",
  geo: "Questions people ask AI search — whether a page answers each one and what ChatGPT, Claude and AI Overviews cite; track questions and run checks.",
  email: "The user's own mailbox and newsletter tool — search and read mail, save draft emails and newsletters for the user to send.",
  cms: "The user's own CMS — read collections and entries, save pages as drafts for the user to publish.",
  crm: "The user's own CRM — look up contacts and deals, add the contacts and notes the user approves.",
  docs: "The user's own docs — read pages, add new pages, rows and comments.",
  community: "Threads in communities the user takes part in (Reddit, LinkedIn, GitHub) — read a thread and post a reply the user wrote or approved; never a new post.",
  issues: "The user's own issue tracker (GitHub Issues, Linear, Jira) — list projects, search existing issues and create the issues the user approves.",
  analytics: "Analysis over this website's Search Console, Analytics and page data in the database — profiling, clustering, forecasting, period comparison, metric drivers; save reports.",
};

function deskWrites(desk: string): string[] {
  const all = Object.values(SCOPES)
    .filter((s) => s.desk === desk)
    .flatMap((s) => s.writes);
  return [...new Set(all)];
}

export function scopeDef(action: string): ScopeDef | null {
  return SCOPES[action] ?? null;
}

export function scopeResponse(action: string, desks: string = ""): AgentScopeResponse {
  const def = SCOPES[action];
  if (!def) {
    throw new MockHttpError(404, `Unknown agent action "${action}". Known: ${Object.keys(SCOPES).join(", ")}.`);
  }
  const extra = desks
    .split(",")
    .map((d) => d.trim())
    .filter((d) => d && d !== def.desk);
  for (const name of extra) {
    if (!DESK_BLURBS[name]) {
      throw new MockHttpError(400, `Unknown desk '${name}'. Loadable: ${Object.keys(DESK_BLURBS).sort().join(", ")}.`);
    }
  }
  const loaded = new Set([def.desk, ...extra]);
  const writes = [...new Set([...def.writes, ...extra.flatMap(deskWrites)])];
  return {
    action,
    writes,
    desk: def.desk,
    createToolName: def.create ?? null,
    global: def.global === true,
    allowAttachments: def.attachments !== false,
    limits: def.limits ?? STANDARD,
    providers: def.providers ?? [],
    localTools: def.localTools ?? [],
    silentWrites: def.silent ?? [],
    desks: Object.entries(DESK_BLURBS)
      .filter(([name]) => !loaded.has(name))
      .sort(([a], [c]) => a.localeCompare(c))
      .map(([name, blurb]) => ({
        name,
        blurb,
        brief: `The ${name} desk is loaded. Its tools are in your tool list now. Writes it adds: ${deskWrites(name).map((w) => `\`${w}\``).join(", ") || "none"}.`,
      })),
    systemPrompt: def.prompt,
  };
}
