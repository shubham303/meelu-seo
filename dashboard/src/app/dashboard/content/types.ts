export type { ContentPiece, ContentPieceSlim } from "@/lib/types";

type IssueState = "open" | "fixed" | "dismissed";

export interface PieceIssue {
  id: string;
  pieceId: string;
  tool: string;
  code: string;
  title: string;
  detail?: string | null;
  anchorText: string | null;
  suggestion: string | null;
  state: IssueState;
  createdAt: string;
  updatedAt: string;
}

const TOOL_LABELS: Record<string, string> = {
  readability: "Reading ease",
  similarity: "Overlap with your pages",
  seo: "Search basics",
  ai_detector: "Reads as AI-written",
  page_rules: "Page rules",
};

export function toolLabel(tool: string): string {
  return TOOL_LABELS[tool] ?? tool.replace(/_/g, " ");
}
