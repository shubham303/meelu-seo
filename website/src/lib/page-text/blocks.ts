
import * as cheerio from "cheerio";
import { MAX_BLOCKS, MAX_EXTRACT_CHARS, type BlockKind, type PageBlock } from "./types";

const STRIPPED =
  "script, style, noscript, svg, template, iframe, object, embed, canvas, " +
  "nav, header, footer, aside, form, button, select, textarea, label, " +
  "[hidden], [aria-hidden='true'], [role='navigation'], " +
  "[role='banner'], [role='contentinfo'], [role='search'], [role='complementary']";

const BLOCK_SELECTOR =
  "p, li, h1, h2, h3, h4, h5, h6, blockquote, dd, dt, figcaption, td, th";

function kindOf(tag: string): BlockKind {
  if (/^h[1-6]$/.test(tag)) return "heading";
  if (tag === "li" || tag === "dd" || tag === "dt") return "list-item";
  if (tag === "blockquote") return "quote";
  if (tag === "td" || tag === "th") return "cell";
  if (tag === "figcaption") return "caption";
  return "paragraph";
}

export function countWords(text: string): number {
  return text.split(/\s+/).filter(Boolean).length;
}

function tidy(text: string): string {
  return text.replace(/\s+/g, " ").trim();
}

function paragraphsIn(text: string): string[] {
  return text
    .split(/\n\s*\n+/)
    .map(tidy)
    .filter((part) => part.length > 0);
}

export interface SplitResult {
  blocks: PageBlock[];
  truncated: boolean;
  pageWords: number;
}

export function splitBlocks(html: string): SplitResult {
  const $ = cheerio.load(html.slice(0, MAX_EXTRACT_CHARS * 6));

  $(STRIPPED).remove();

  $("br").replaceWith("\n");

  const root = $("body").length > 0 ? $("body") : $("*").first();

  const blocks: PageBlock[] = [];
  const seen = new Set<string>();
  let truncated = false;
  let chars = 0;

  const push = (tag: string, kind: BlockKind, level: number | null, text: string) => {
    if (blocks.length >= MAX_BLOCKS || chars + text.length > MAX_EXTRACT_CHARS) {
      truncated = true;
      return;
    }
    chars += text.length + 1;
    blocks.push({
      index: blocks.length + 1,
      tag,
      kind,
      ...(level ? { level } : {}),
      text,
      words: countWords(text),
    });
  };

  root.find(BLOCK_SELECTOR).each((_, el) => {
    if (truncated) return;

    const node = $(el);
    if (node.find(BLOCK_SELECTOR).length > 0) return;

    const tag = (el.tagName ?? "p").toLowerCase();
    const isHeading = /^h[1-6]$/.test(tag);
    const raw = node.text();
    if (tidy(raw).length < 2) return;

    if (isHeading && tidy(node.find("a").text()) === tidy(raw)) return;

    const parts = paragraphsIn(raw);
    const asParagraphs = parts.length > 1 && !isHeading;
    const level = /^h([1-6])$/.exec(tag);

    for (const part of parts) {
      const key = `${tag}:${part.toLowerCase()}`;
      if (seen.has(key)) continue;
      seen.add(key);

      push(
        asParagraphs ? "p" : tag,
        asParagraphs ? "paragraph" : kindOf(tag),
        level ? Number(level[1]) : null,
        part,
      );
      if (truncated) return;
    }
  });

  return { blocks, truncated, pageWords: countWords(tidy(root.text())) };
}
