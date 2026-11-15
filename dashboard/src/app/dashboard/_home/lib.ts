import type { SiteAgent } from "@/components/agents";
import type { DeskId } from "@/components/desks";

export type Stage = "just" | "first" | "settled";

export type HomeAgent = SiteAgent & { desk: DeskId; deskEnabled: boolean };

export const DAY_MS = 86_400_000;

export const FIRST_DAYS = 28;

export function firstSentence(text: string | null | undefined): string {
  const clean = (text ?? "").replace(/\s+/g, " ").trim();
  const match = /^.+?[.!?](?=\s|$)/.exec(clean);
  const sentence = match ? match[0] : clean;
  return sentence.length > 240 ? `${sentence.slice(0, 237).trimEnd()}…` : sentence;
}

export function nameList(names: string[], max = 3): string {
  if (names.length === 0) return "";
  const shown = names.slice(0, max);
  const rest = names.length - shown.length;
  if (rest > 0) return `${shown.join(", ")} and ${rest} more`;
  if (shown.length === 1) return shown[0];
  return `${shown.slice(0, -1).join(", ")} and ${shown[shown.length - 1]}`;
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n.toLocaleString("en-US")} ${n === 1 ? one : many}`;
}

export function isToday(iso: string, now: number): boolean {
  return new Date(iso).toDateString() === new Date(now).toDateString();
}

export function clockTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}

export function dayLabel(iso: string, now: number): string {
  if (isToday(iso, now)) return `today at ${clockTime(iso)}`;
  if (isToday(new Date(new Date(iso).getTime() + DAY_MS).toISOString(), now)) return `yesterday at ${clockTime(iso)}`;
  const d = new Date(iso);
  if (now - d.getTime() < 6 * DAY_MS) return `${d.toLocaleDateString("en-US", { weekday: "long" })} at ${clockTime(iso)}`;
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export function futureDay(ms: number, now: number): string {
  const days = Math.round((ms - now) / DAY_MS);
  if (days <= 0) return "soon";
  if (days === 1) return "tomorrow";
  if (days < 7) return new Date(ms).toLocaleDateString("en-US", { weekday: "long" });
  return new Date(ms).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export function greeting(now: number): string {
  const h = new Date(now).getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
}
