export type Platform = "twitter" | "linkedin" | "reddit";

interface SocialConnection {
  connectionId: string;
  status: string;
  label?: string | null;
}

export interface SocialAccount {
  desk: string;
  app: Platform;
  name: string;
  connections: SocialConnection[];
}

export interface SocialPost {
  id: string;
  connectionId?: string;
  accountLabel?: string;
  tweetId?: string;
  postUrn?: string;
  authorUrn?: string;
  visibility?: string;
  text: string;
  url?: string;
  links: string[];
  postedAt: string;
  impressions?: number;
  likes?: number;
  comments?: number;
  reposts?: number;
  quotes?: number;
  bookmarks?: number;
  score?: number;
  redditId?: string;
  subreddit?: string;
  title?: string;
  metricsRefreshedAt?: string;
  metricsError?: string;
}

export type DraftState = "draft" | "posted" | "discarded";

export interface SocialDraft {
  id: string;
  network: Platform;
  text: string;
  links: string[];
  subreddit?: string;
  title?: string;
  reason?: string;
  createdBy: "user" | "meelu" | "agent";
  state: DraftState;
  postUrl?: string;
  createdAt: string;
  updatedAt: string;
}
