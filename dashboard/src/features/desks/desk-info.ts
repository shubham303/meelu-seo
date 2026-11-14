import type { AgentLastRun, AgentNeed } from "@/components/agents";
import { NEED_LABEL } from "@/components/agents";
import type { DeskId } from "@/components/desks";

export const DESK_ORDER: DeskId[] = [
  "seo",
  "technical-seo",
  "analytics",
  "internal-links",
  "backlinks",
  "geo",
  "local-seo",
  "social",
];

export const DEFAULT_DESKS: DeskId[] = ["seo", "technical-seo", "analytics", "internal-links"];

export const DESK_DOES: Record<DeskId, string> = {
  seo: "Keywords, pages to write and pages to improve",
  "technical-seo": "Problems on your pages, checked the way Google reads them",
  analytics: "What changed in your traffic and signups, and why",
  "internal-links": "Links between your own pages, and pages nothing links to",
  backlinks: "Sites that could link to you",
  geo: "Whether ChatGPT and other AI tools recommend you",
  "local-seo": "Your Google Business Profile and reviews",
  social: "Write and post on X and LinkedIn with Meelu",
};

const SKIP_REASON: Record<string, string> = {
  nothing_new: "nothing new to look at",
  billing: "paused: not enough credits",
};

export function skipText(reason: string | null | undefined): string {
  if (!reason) return "skipped";
  if (SKIP_REASON[reason]) return SKIP_REASON[reason];
  const need = reason.startsWith("needs_") ? (reason.slice(6) as AgentNeed) : null;
  if (need && NEED_LABEL[need]) return `waiting for ${NEED_LABEL[need]}`;
  return reason.replace(/_/g, " ");
}

export function needList(needs: AgentNeed[]): string {
  const names = needs.map((n) => NEED_LABEL[n] ?? n);
  if (names.length <= 1) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

function ago(iso: string | null | undefined): string {
  if (!iso) return "";
  const then = new Date(iso).getTime();
  const minutes = Math.round((Date.now() - then) / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export function lastRunText(run: AgentLastRun | null): string {
  if (!run) return "not run yet";
  if (run.status === "running") return "running now";
  if (run.status === "queued") return "about to run";
  if (run.status === "failed") return `did not finish ${ago(run.finishedAt)}`.trim();
  if (run.status === "skipped") return `${skipText(run.skipReason)} · ${ago(run.finishedAt)}`;
  return `ran ${ago(run.finishedAt)}`;
}

export function everyText(days: number): string {
  return days === 1 ? "every day" : `every ${days} days`;
}
