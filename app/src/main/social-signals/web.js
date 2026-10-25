import { jsonCall } from "./llm.js";
import { foundKeys, postedDate, resultsBlock, searchAll, searchQueries, urlKey } from "./search.js";

export const WEB_PLATFORM = "web";
export const WEB_OPTION = { id: WEB_PLATFORM, label: "Web search", access: "web", available: true };
export const MAX_AGE_DAYS = 30;
const MAX_POSTS = 15;
const MAX_SEARCHES = 3;
const LINE_CONCURRENCY = 3;
const MAX_TEXT_CHARS = 2000;

const PLATFORM_HOSTS = {
  reddit: ["reddit.com", "redd.it"],
  x: ["x.com", "twitter.com"],
  linkedin: ["linkedin.com"],
  facebook: ["facebook.com"],
  hackernews: ["news.ycombinator.com"],
  stackexchange: ["stackexchange.com", "stackoverflow.com", "superuser.com", "serverfault.com", "askubuntu.com"],
  devto: ["dev.to"],
  github: ["github.com"],
  bluesky: ["bsky.app"],
};

export const WEB_SEARCHED_PLATFORMS = ["reddit", "x", "linkedin", "facebook"];

export function hostsOf(platforms) {
  return [...new Set((platforms ?? []).flatMap((p) => PLATFORM_HOSTS[p] ?? []))];
}

function system(siteContext, today) {
  return `Today is ${today}. You find public conversations a marketer could join with a helpful reply.
${siteContext ? `\nThe marketer's site:\n${siteContext}\n` : ""}
You are given web search results. Pick the conversations where someone raises what the marketer's line describes, as many distinct ones as there are, up to ${MAX_POSTS}. Return only places where a reply can be posted: forum threads, Q&A pages, community posts and comment threads. Leave out articles, listicles, product pages, news and anything without a way to answer. Who counts is decided only by the line; add no rule of your own.

Reply with ONLY a JSON object, no prose and no code fences, of this exact shape:
{"posts":[{"url":"...","title":"...","text":"...","author":"...","handle":"...","published":"YYYY-MM-DD"}]}

- At most ${MAX_POSTS} posts, only ones in the search results, each a different conversation.
- url: the result's address exactly as given.
- title: the thread or question title.
- text: what the person wrote, in their own words, from the result. A few sentences at most.
- author: their name or handle when shown, else empty.
- handle: their username as shown on the platform, such as u/name on Reddit or @name on X, else empty.
- published: the date the conversation started as YYYY-MM-DD when the result shows it, else empty. Leave out conversations the result shows are older than ${MAX_AGE_DAYS} days.
- Never invent a post, a quote, a date or a URL.`;
}

function cleanUrl(value) {
  const raw = String(value ?? "").trim();
  if (!raw) return null;
  try {
    const url = new URL(raw.includes("://") ? raw : `https://${raw}`);
    return url.protocol === "http:" || url.protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}

function onHost(url, hosts) {
  const host = url.hostname.toLowerCase().replace(/^www\./, "");
  return hosts.some((h) => host === h || host.endsWith(`.${h}`));
}

const URL_HANDLES = {
  x: /^\/([A-Za-z0-9_]{1,15})\/status\//,
  linkedin: /^\/posts\/([A-Za-z0-9-]+?)_/,
  reddit: /^\/user\/([A-Za-z0-9_-]+)/,
};

export function handleOf(platform, url, said) {
  const fromUrl = URL_HANDLES[platform]?.exec(url.pathname)?.[1];
  if (fromUrl) return fromUrl;
  const clean = String(said ?? "").trim().replace(/^@/, "").replace(/^u\//i, "");
  return /^[A-Za-z0-9_.-]{2,40}$/.test(clean) ? clean : null;
}

export function webPosts(parsed, { only = [], skipped = [], platform = null } = {}, found = null, now = Date.now()) {
  const out = [];
  for (const p of Array.isArray(parsed?.posts) ? parsed.posts : []) {
    const url = cleanUrl(p?.url);
    const posted = postedDate(p?.published, MAX_AGE_DAYS, now);
    const title = String(p?.title ?? "").trim() || null;
    const text = String(p?.text ?? "").trim().slice(0, MAX_TEXT_CHARS) || null;
    if (!url || !posted.recent || (!title && !text)) continue;
    if (found && !found.has(urlKey(url.toString()))) continue;
    if (only.length ? !onHost(url, only) : onHost(url, skipped)) continue;
    out.push({
      url: url.toString(),
      title,
      text,
      authorName: String(p?.author ?? "").trim() || null,
      authorHandle: platform ? handleOf(platform, url, p?.handle) : null,
      postedAt: posted.at,
    });
  }
  return out.slice(0, MAX_POSTS);
}

async function inPool(items, size, work) {
  const out = new Array(items.length);
  let cursor = 0;
  const worker = async () => {
    while (cursor < items.length) {
      const index = cursor;
      cursor += 1;
      out[index] = await work(items[index]);
    }
  };
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, worker));
  return out;
}

export function lineQueries(line) {
  return searchQueries([line.text, ...(line.keywords ?? [])], MAX_SEARCHES);
}

async function searchLine(line, siteContext, scope, target) {
  const today = new Date().toISOString().slice(0, 10);
  try {
    const { results, error } = await searchAll(
      lineQueries(line),
      { allowedDomains: scope.only, excludedDomains: scope.skipped },
      target,
    );
    if (error) throw error;
    if (results.length === 0) return { posts: [], error: null };
    const parsed = await jsonCall(
      system(siteContext, today),
      `The line:\n${line.text}\n\nSearch results:\n${resultsBlock(results)}`,
      target,
    );
    return { posts: webPosts(parsed, scope, foundKeys(results)), error: null };
  } catch (err) {
    return { posts: [], error: err instanceof Error ? err.message : String(err) };
  }
}

export const SKIP_HOURS = 12;

export function lineKey(text) {
  return String(text ?? "").toLowerCase().split(/\s+/).filter(Boolean).join(" ");
}

export function recentLines(lines, searches, now = Date.now()) {
  const at = new Map(searches.map((row) => [lineKey(row.query), row.searchedAt]));
  const fresh = [];
  const skippedQueries = [];
  for (const line of lines) {
    const when = at.get(lineKey(line.text));
    const time = Date.parse(when ?? "");
    if (!Number.isNaN(time) && now - time < SKIP_HOURS * 60 * 60 * 1000) {
      skippedQueries.push({ query: line.text, searchedAt: when });
    } else {
      fresh.push(line);
    }
  }
  return { fresh, skippedQueries };
}

export function searchScope(source, selected) {
  if (source === WEB_PLATFORM) {
    return { only: [], skipped: hostsOf(selected.filter((p) => p !== WEB_PLATFORM)), platform: null };
  }
  return { only: PLATFORM_HOSTS[source] ?? [], skipped: [], platform: source };
}

export async function searchWebLines({ lines, siteContext, source, selected, guard }, target) {
  const scope = searchScope(source, selected);
  const outcomes = await inPool(lines, LINE_CONCURRENCY, (line) => {
    guard();
    return searchLine(line, siteContext, scope, target);
  });
  const failed = outcomes.filter((o) => o.error);
  return {
    posts: outcomes.flatMap((o) => o.posts),
    searchedLines: outcomes.length,
    failedLines: failed.length,
    searchedQueries: lines.filter((_, i) => !outcomes[i].error).map((line) => line.text),
    error: failed[0]?.error ?? null,
  };
}
