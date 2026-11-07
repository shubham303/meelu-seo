export type Verdict =
  | "ai"
  | "human"
  | "mixed"
  | "unclear"
  | "too-short";

export type ConfidenceBand = "low" | "moderate" | "reasonable";

export type Chunk = {
  index: number;
  text: string;
  words: number;
  start: number;
  end: number;
};

export type ScoredChunk = Chunk & {
  ai: number;
};

export type SignalSpan = {
  index: number;
  start: number;
  end: number;
  text: string;
  detail: string;
};

export type Signal = {
  id: string;
  label: string;
  value: string;
  note: string;
  leaning: "ai" | "human" | "neutral";
  trigger: string;
  spans: SignalSpan[];
  totalSpans: number;
};

export type Analysis = {
  score: number;
  median: number;
  verdict: Verdict;
  confidence: number;
  confidenceBand: ConfidenceBand;
  words: number;
  chunks: ScoredChunk[];
  flagged: ScoredChunk[];
  spread: number;
  text: string;
  signals: Signal[];
};

export type LoadProgress = {
  percent: number;
  loadedBytes: number;
  totalBytes: number;
  message: string;
};
