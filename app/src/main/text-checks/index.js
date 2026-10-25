import { checkReadability } from "@meelu/readability";
import { checkAiDetect } from "./ai-detect.js";
import { checkPageRules } from "./page-rules.js";
import { checkSimilarity } from "./similarity.js";

const CHECKS = {
  readability: async (text) => {
    const result = checkReadability(text);
    return {
      summary: result.grade === null ? null : { grade: result.grade, gradeLabel: result.gradeLabel, flesch: result.flesch, reliable: result.reliable },
      issues: result.issues,
    };
  },
  similarity: checkSimilarity,
  ai_detector: checkAiDetect,
  page_rules: checkPageRules,
};

export async function runTextChecks({ text, siteId, excludePageIds } = {}, { cookieHeader = "", modelDir = null } = {}) {
  const body = typeof text === "string" ? text : "";
  const context = {
    siteId,
    cookieHeader,
    modelDir,
    excludePageIds: Array.isArray(excludePageIds) ? excludePageIds : [],
  };
  const results = {};
  for (const [tool, check] of Object.entries(CHECKS)) results[tool] = await check(body, context);
  return results;
}
