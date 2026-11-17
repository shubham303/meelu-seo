import type { SiteAgent } from "@/components/agents";
import type { DeskId } from "@/components/desks";

export type HomeAgent = SiteAgent & { desk: DeskId; deskEnabled: boolean };

export const DAY_MS = 86_400_000;

export function firstSentence(text: string | null | undefined): string {
  const clean = (text ?? "").replace(/\s+/g, " ").trim();
  const match = /^.+?[.!?](?=\s|$)/.exec(clean);
  const sentence = match ? match[0] : clean;
  return sentence.length > 240 ? `${sentence.slice(0, 237).trimEnd()}…` : sentence;
}

export function someNames(names: string[]): string {
  if (names.length === 0) return "";
  if (names.length === 1) return names[0];
  if (names.length <= 3) return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
  return `${names.slice(0, 2).join(", ")} and other agents`;
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n.toLocaleString("en-US")} ${n === 1 ? one : many}`;
}

export function daysAgo(iso: string, now: number): string {
  const days = Math.floor((now - new Date(iso).getTime()) / DAY_MS);
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  return `${days} days ago`;
}

export function inDays(ms: number, now: number): string {
  const days = Math.ceil((ms - now) / DAY_MS);
  if (days <= 0) return "soon";
  if (days === 1) return "tomorrow";
  return `in ${days} days`;
}
