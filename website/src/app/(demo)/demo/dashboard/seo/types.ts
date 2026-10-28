export type SearchIntent =
  | "informational"
  | "navigational"
  | "commercial"
  | "transactional";

export type ClusterImportance = "hot" | "warm" | "cold";

export interface KeywordCluster {
  id: string;
  mainKeyword: string;
  keywords: string[];
  coreKeyword?: string;
  seeds: string[];
  locationCode: number;
  languageCode: string;
  country?: string;
  volume: number;
  intent?: SearchIntent;
  importance?: ClusterImportance;
  isRanked: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface Competitor {
  id: string;
  domain: string;
  domainRank?: number;
  backlinksFetchedAt?: string;
  createdAt: string;
  backlinks: number;
}

export interface CompetitorsChange {
  added: string[];
  removed: string[];
  unchanged: string[];
  competitors: string[];
}

export interface BacklinkOpportunity {
  domain: string;
  linksTo: string[];
  domainRank?: number;
  domainSpamScore?: number;
  backlinkSpamScore?: number;
  dofollow: boolean;
  exampleUrl: string;
  exampleAnchor?: string;
}

export interface TrackedKeyword {
  keyword: string;
  position?: number;
  change?: number;
  url?: string;
  history: Array<number | null>;
  volume?: number;
  demand?: "rising" | "steady" | "falling" | "seasonal";
}

export interface TrackedOverview {
  locationCode: number;
  languageCode: string;
  markets: Array<{
    locationCode: number;
    languageCode: string;
    country?: string;
  }>;
  months: string[];
  stats: { tracked: number; topTen: number; moved: number; notRanking: number };
  keywords: TrackedKeyword[];
}

export interface CompetingPage {
  page: string;
  pageId?: string;
  title?: string;
  clicks: number;
  impressions: number;
  position?: number;
  clickShare?: number;
  impressionShare: number;
}

export interface CannibalizedQuery {
  query: string;
  clicks: number;
  impressions: number;
  position?: number;
  split: number;
  score: number;
  pages: CompetingPage[];
}

export interface CannibalizedQueries {
  hasData: boolean;
  lastDay?: string;
  days: number;
  total: number;
  rows: CannibalizedQuery[];
}

export interface DuplicatePage {
  pageId: string;
  url: string;
  title?: string;
  h1?: string;
  wordCount?: number;
  inlinks: number;
  canonical: "self" | "none";
  indexState?: string;
  googleCanonical?: string;
}

export interface DuplicatePair {
  kind: "exact" | "near";
  similarity: number;
  titleSimilarity: number;
  sameH1: boolean;
  a: DuplicatePage;
  b: DuplicatePage;
}

export interface NearDuplicates {
  pagesChecked: number;
  pagesEmbedded: number;
  threshold: number;
  total: number;
  rows: DuplicatePair[];
}

export type SeoSuggestionState = "open" | "approved" | "rejected" | "done";

export type SeoSuggestionPriority = "p0" | "p1" | "p2" | "p3";

export interface SeoSuggestion {
  id: string;
  siteId: string;
  title: string;
  suggestion: string;
  evidence: string;
  urls: string[];
  keyword?: string;
  priority: SeoSuggestionPriority;
  state: SeoSuggestionState;
  rejectionReason?: string;
  reportId?: string;
  createdAt: string;
  updatedAt: string;
}
