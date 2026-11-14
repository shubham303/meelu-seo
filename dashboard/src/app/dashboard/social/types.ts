export type Platform = "twitter" | "linkedin";

export interface SocialConnection {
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
  metricsRefreshedAt?: string;
  metricsError?: string;
}
