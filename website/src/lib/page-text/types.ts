
export type BlockKind = "heading" | "paragraph" | "list-item" | "quote" | "cell" | "caption";

export interface PageBlock {
  index: number;
  tag: string;
  kind: BlockKind;
  level?: number;
  text: string;
  words: number;
}

export interface PageExtract {
  title: string | null;
  blocks: PageBlock[];
  text: string;
  words: number;
  truncated: boolean;
  usedFallback: boolean;
}

export const MAX_BLOCKS = 400;

export const MAX_EXTRACT_CHARS = 200_000;
