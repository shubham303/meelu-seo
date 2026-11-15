import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";
import { renderMarkdown } from "@/lib/blog";
import {
  PAGE_DRAFT_CREDITS,
  formatCount,
  formatUsd,
  planPriceCents,
  plans,
  websitesLabel,
} from "@/lib/plans";

type ComparisonFaq = { question: string; answer: string };

export type ComparisonMeta = {
  slug: string;
  competitor: string;
  competitorUrl: string;
  category: string;
  title: string;
  description: string;
  metaTitle: string;
  metaDescription: string;
  summary: string;
  date: string;
  checked: string;
  faq: ComparisonFaq[];
};

export type Comparison = ComparisonMeta & { html: string };

const comparisonsDir = path.join(process.cwd(), "content", "alternatives");

function planToken(token: string, kind: string, key: string, period?: string): string {
  if (kind === "draft-credits") return formatCount(PAGE_DRAFT_CREDITS);
  const plan = plans.find((p) => p.key === key);
  if (!plan) throw new Error(`Unknown plan in ${token}`);
  if (kind === "price") return formatUsd(planPriceCents(plan, period === "yearly" ? "yearly" : "monthly"));
  if (kind === "pages") return formatCount(plan.pagesPerWebsite);
  if (kind === "websites") return websitesLabel(plan.maxWebsites);
  if (kind === "credits") return formatCount(plan.monthlyCredits);
  throw new Error(`Unknown plan token ${token}`);
}

function fillPlanValues(text: string): string {
  return text.replace(
    /\{\{(draft-credits|price|pages|websites|credits)(?::([a-z]+))?(?::(monthly|yearly))?\}\}/g,
    (token, kind: string, key = "", period?: string) => planToken(token, kind, key, period),
  );
}

function parseMeta(slug: string, data: Record<string, unknown>): ComparisonMeta {
  const text = (value: unknown, fallback: string) => fillPlanValues(String(value ?? fallback));
  const title = text(data.title, slug);
  const description = text(data.description, "");
  return {
    slug,
    competitor: String(data.competitor ?? slug),
    competitorUrl: String(data.competitorUrl ?? ""),
    category: String(data.category ?? ""),
    title,
    description,
    metaTitle: text(data.metaTitle, title),
    metaDescription: text(data.metaDescription, description),
    summary: text(data.summary, description),
    date: String(data.date ?? ""),
    checked: String(data.checked ?? data.date ?? ""),
    faq: Array.isArray(data.faq)
      ? data.faq.map((item: Record<string, unknown>) => ({
          question: text(item.question, ""),
          answer: text(item.answer, ""),
        }))
      : [],
  };
}

export function listComparisons(): ComparisonMeta[] {
  if (!fs.existsSync(comparisonsDir)) return [];
  return fs
    .readdirSync(comparisonsDir)
    .filter((f) => f.endsWith(".md"))
    .map((f) => {
      const slug = f.replace(/\.md$/, "");
      const { data } = matter(fs.readFileSync(path.join(comparisonsDir, f), "utf8"));
      return parseMeta(slug, data);
    })
    .sort((a, b) => a.competitor.localeCompare(b.competitor));
}

export async function getComparison(slug: string): Promise<Comparison | null> {
  const file = path.join(comparisonsDir, `${slug}.md`);
  if (!path.resolve(file).startsWith(comparisonsDir) || !fs.existsSync(file)) return null;
  const { data, content } = matter(fs.readFileSync(file, "utf8"));
  return { ...parseMeta(slug, data), html: await renderMarkdown(fillPlanValues(content)) };
}
