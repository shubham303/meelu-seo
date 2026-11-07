export type LinkState =
  | "ok"
  | "broken"
  | "redirect"
  | "blocked"
  | "no-answer"
  | "unchecked";

export type LinkSource = {
  page: string;
  anchor: string;
  rel: string | null;
};

export type CheckedLink = {
  url: string;
  state: LinkState;
  status: number | null;
  reason: string;
  side: "internal" | "external";
  asset: "link" | "image";
  redirectTo: string | null;
  redirectHops: number;
  responseMs: number | null;
  sources: LinkSource[];
  sourceCount: number;
};

type LinkCheckSummary = {
  pagesCrawled: number;
  linksFound: number;
  linksChecked: number;
  uncheckedCount: number;
  broken: number;
  redirects: number;
  blocked: number;
  noAnswer: number;
  ok: number;
  brokenInternal: number;
  brokenExternal: number;
  brokenImages: number;
  durationMs: number;
  limitReached: boolean;
};

export type LinkCheckResult = {
  input: string;
  origin: string;
  scope: "site" | "sitemap" | "page";
  startedAt: string;
  summary: LinkCheckSummary;
  links: CheckedLink[];
  pages: Array<{
    url: string;
    status: number | null;
    linksOut: number;
    broken: number;
  }>;
  notes: string[];
};
