export type MatchKind = "exact" | "near" | "close";

export type Band = "original" | "partial" | "high";

export type SentenceRef = {
  index: number;
  text: string;
  start: number;
  end: number;
  words: number;
  eligible: boolean;
};

export type SentenceMatch = {
  a: number;
  b: number;
  score: number;
  cosine: number;
  overlap: number;
  kind: MatchKind;
};

export type SharedPassage = {
  text: string;
  words: number;
  aStart: number;
  aEnd: number;
  bStart: number;
  bEnd: number;
  aSentence: number;
  bSentence: number;
};

export type SideReport = {
  label: "A" | "B";
  chars: number;
  words: number;
  sentenceCount: number;
  sentences: SentenceRef[];
  coverage: number;
  verbatim: number;
  containment: number;
  matchedWords: number;
  judgedWords: number;
  unique: number[];
  truncated: boolean;
  text: string;
};

export type SimilarityResult = {
  overall: number;
  band: Band;
  verdict: string;
  advice: string;
  a: SideReport;
  b: SideReport;
  matches: SentenceMatch[];
  reverse: SentenceMatch[];
  passages: SharedPassage[];
  longestPassageWords: number;
  exactSentences: number;
  nearSentences: number;
  durationMs: number;
};
