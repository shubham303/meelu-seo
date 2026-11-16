import type { Platform, SocialAccount } from "./types";

export const ASK_ACTION = "ask-social";

export const PLATFORMS: Record<
  Platform,
  { label: string; mark: string; bg: string; limit: number; blurb: string }
> = {
  linkedin: { label: "LinkedIn", mark: "in", bg: "#0a66c2", limit: 3000, blurb: "Post as yourself" },
  twitter: { label: "X", mark: "X", bg: "#0f172a", limit: 280, blurb: "Post from your X account" },
  reddit: { label: "Reddit", mark: "r/", bg: "#ff4500", limit: 40000, blurb: "Post in the subreddits you pick" },
};

export const ORDER: Platform[] = ["linkedin", "twitter", "reddit"];

export const REDDIT_TITLE_LIMIT = 300;

export function activeOf(accounts: SocialAccount[] | null, platform: Platform) {
  return (
    (accounts ?? []).find((a) => a.app === platform)?.connections.filter((c) => c.status === "ACTIVE") ?? []
  );
}

export function cleanSubreddit(value: string): string {
  return value.trim().replace(/^\/?r\//i, "").replace(/\/+$/, "");
}

export function Mark({ platform, size = 36 }: { platform: Platform; size?: number }) {
  const p = PLATFORMS[platform];
  return (
    <div
      className="flex shrink-0 items-center justify-center rounded-[10px] font-bold text-white"
      style={{ background: p.bg, width: size, height: size, fontSize: Math.round(size * 0.4) }}
      aria-hidden
    >
      {p.mark}
    </div>
  );
}
