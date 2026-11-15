type Label = { doing: string; done: string };

const KNOWN: Record<string, Label> = {
  run_sql: { doing: "Looking up your site's data", done: "Looked up your site's data" },
  web_search: { doing: "Searching the web", done: "Searched the web" },
  read_web_page: { doing: "Reading a web page", done: "Read a web page" },
  search_page: { doing: "Searching your pages", done: "Searched your pages" },
  add_desk: { doing: "Bringing in another desk", done: "Brought in another desk" },
  remove_desk: { doing: "Putting a desk away", done: "Put a desk away" },
  save_insight: { doing: "Saving an insight", done: "Saved an insight" },
  save_seo_suggestion: { doing: "Saving a suggestion", done: "Saved a suggestion" },
  update_seo_suggestion: { doing: "Updating a suggestion", done: "Updated a suggestion" },
  save_local_suggestion: { doing: "Saving a suggestion", done: "Saved a suggestion" },
  save_link_suggestion: { doing: "Saving a link suggestion", done: "Saved a link suggestion" },
  save_pillar_suggestion: { doing: "Saving a pillar page idea", done: "Saved a pillar page idea" },
  save_review_reply_drafts: { doing: "Drafting review replies", done: "Drafted review replies" },
  save_note: { doing: "Saving a note", done: "Saved a note" },
  create_site_issue: { doing: "Recording a site problem", done: "Recorded a site problem" },
  get_serp_results: { doing: "Checking Google results", done: "Checked Google results" },
  get_search_suggestions: { doing: "Checking Google's suggestions", done: "Checked Google's suggestions" },
  keyword_serp_history: { doing: "Checking ranking history", done: "Checked ranking history" },
  seo_ranked_keywords: { doing: "Checking ranked keywords", done: "Checked ranked keywords" },
  seo_relevant_pages: { doing: "Checking competitor pages", done: "Checked competitor pages" },
  seo_trend: { doing: "Checking search trends", done: "Checked search trends" },
  seo_lighthouse: { doing: "Measuring page speed", done: "Measured page speed" },
  seo_llm_mentions: { doing: "Checking AI answers", done: "Checked AI answers" },
  track_keyword_volumes: { doing: "Checking search volumes", done: "Checked search volumes" },
  fetch_backlinks: { doing: "Fetching backlinks", done: "Fetched backlinks" },
  list_backlink_opportunities: { doing: "Looking for backlink ideas", done: "Looked for backlink ideas" },
  add_backlink_prospect: { doing: "Saving a backlink idea", done: "Saved a backlink idea" },
  geo_check_queries: { doing: "Checking AI search answers", done: "Checked AI search answers" },
  sync_business_profile: { doing: "Reading your Business Profile", done: "Read your Business Profile" },
  refresh_social_metrics: { doing: "Refreshing post numbers", done: "Refreshed post numbers" },
  review_link_suggestions: { doing: "Reviewing link ideas", done: "Reviewed link ideas" },
};

const ANALYSIS = new Set([
  "add_predictions",
  "analyze_association",
  "association_matrix",
  "causal_effect",
  "cluster",
  "compare_periods",
  "decompose",
  "detect_changepoints",
  "detect_outliers",
  "evaluate",
  "explain_metric",
  "explain_prediction",
  "feature_importance",
  "forecast",
  "group_aggregate",
  "market_basket",
  "profile_clusters",
  "reduce_dimensions",
  "retention_cohorts",
  "rfm",
  "train_classifier",
  "train_regressor",
]);

const VERBS: Record<string, [string, string]> = {
  save: ["Saving", "Saved"],
  update: ["Updating", "Updated"],
  delete: ["Removing", "Removed"],
  remove: ["Removing", "Removed"],
  create: ["Creating", "Created"],
  add: ["Adding", "Added"],
  propose: ["Proposing", "Proposed"],
  list: ["Listing", "Listed"],
  get: ["Getting", "Got"],
  fetch: ["Fetching", "Fetched"],
  search: ["Searching", "Searched"],
  rank: ["Ranking", "Ranked"],
  screen: ["Checking", "Checked"],
  publish: ["Publishing", "Published"],
  reply: ["Replying", "Replied"],
  dismiss: ["Dismissing", "Dismissed"],
  reconcile: ["Tidying", "Tidied"],
  start: ["Starting", "Started"],
  finish: ["Finishing", "Finished"],
};

const WORDS: Record<string, string> = { seo: "SEO", geo: "AI search", serp: "Google results", sql: "data" };

function words(parts: string[]): string {
  return parts.map((p) => WORDS[p] ?? p).join(" ");
}

export function toolLabel(name: string): Label {
  const short = name.replace(/^mcp__[^_]+__/, "");
  const known = KNOWN[short];
  if (known) return known;
  if (ANALYSIS.has(short)) return { doing: "Running an analysis", done: "Ran an analysis" };
  const [first, ...rest] = short.split(/[_-]+/).filter(Boolean);
  const verb = first ? VERBS[first] : undefined;
  if (verb && rest.length > 0) {
    const object = words(rest);
    return { doing: `${verb[0]} ${object}`, done: `${verb[1]} ${object}` };
  }
  const all = words(short.split(/[_-]+/).filter(Boolean));
  return { doing: `Working on ${all}`, done: `Worked on ${all}` };
}

export function stepLine(step: string | null | undefined): string {
  return step ? toolLabel(step).doing : "Getting started";
}
