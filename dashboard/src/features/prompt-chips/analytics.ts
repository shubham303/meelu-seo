import { plainChips, type PromptChip } from "./lib";

export const ask: PromptChip[] = [
  ...plainChips([
    "Where did clicks change in the last 28 days, and which pages drove it?",
    "Which queries gain impressions but lose clicks?",
    "Forecast organic clicks for the next 8 weeks.",
    "Which landing pages convert best from organic search?",
  ]),
];
