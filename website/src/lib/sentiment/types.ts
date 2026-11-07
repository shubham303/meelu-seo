import type { ParsedCsv } from "@/lib/csv/parse";

export type { ParsedCsv };

export type Label = "positive" | "negative" | "neutral";

export interface TermHit {
  term: string;
  valence: number;
  weight: number;
}

export interface Scored {
  compound: number;
  positive: number;
  negative: number;
  neutral: number;
  label: Label;
  hits: TermHit[];
}

export interface AnalyzedRow {
  line: number;
  text: string;
  scored: Scored;
  rating: number | null;
  mismatch: boolean;
}

export interface TermCount {
  term: string;
  count: number;
  impact: number;
}

export interface RatingBucket {
  rating: number;
  total: number;
  positive: number;
  neutral: number;
  negative: number;
  avgCompound: number;
}

export interface Summary {
  total: number;
  skipped: number;
  counts: Record<Label, number>;
  share: Record<Label, number>;
  avgCompound: number;
  netSentiment: number;
  positiveTerms: TermCount[];
  negativeTerms: TermCount[];
  ratings: RatingBucket[];
  mismatches: AnalyzedRow[];
  hasRatings: boolean;
}

export interface AnalysisResult {
  rows: AnalyzedRow[];
  summary: Summary;
  textColumn: string;
  ratingColumn: string | null;
  parsed: ParsedCsv;
  elapsedMs: number;
}
