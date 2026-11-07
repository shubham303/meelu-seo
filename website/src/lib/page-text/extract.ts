
import { Readability } from "@mozilla/readability";
import { parseHTML } from "linkedom";
import { countWords, splitBlocks } from "./blocks";
import { MAX_EXTRACT_CHARS, type PageExtract } from "./types";

const CHAR_THRESHOLD = 250;

const COVERAGE_FLOOR = 0.5;

function documentTitle(html: string): string | null {
  const match = /<title[^>]*>([\s\S]{0,300}?)<\/title>/i.exec(html);
  return match ? match[1].replace(/\s+/g, " ").trim() || null : null;
}

export function extractPageText(html: string): PageExtract {
  const capped = html.slice(0, MAX_EXTRACT_CHARS * 6);
  const fallbackTitle = documentTitle(capped);

  let article: { title: string | null; content: string } | null = null;
  try {
    const { document } = parseHTML(capped);
    const parsed = new Readability(document, { charThreshold: CHAR_THRESHOLD }).parse();
    if (parsed?.content) {
      article = { title: parsed.title?.trim() || null, content: parsed.content };
    }
  } catch {
  }

  const whole = splitBlocks(capped);

  let chosen = whole;
  let usedFallback = true;
  let title = fallbackTitle;

  if (article) {
    const inner = splitBlocks(article.content);
    const innerWords = countWords(inner.blocks.map((b) => b.text).join(" "));
    if (innerWords > 0 && innerWords >= whole.pageWords * COVERAGE_FLOOR) {
      chosen = inner;
      usedFallback = false;
      title = article.title ?? fallbackTitle;
    }
  }

  const text = chosen.blocks.map((b) => b.text).join("\n");
  return {
    title,
    blocks: chosen.blocks,
    text,
    words: countWords(text),
    truncated: chosen.truncated,
    usedFallback,
  };
}
