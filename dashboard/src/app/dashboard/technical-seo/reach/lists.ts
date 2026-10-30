export type ReachList =
  | "sitemap-dead"
  | "broken"
  | "not-in-sitemap"
  | "orphans"
  | "unreachable"
  | "deep";

export const REACH_LISTS: ReachList[] = [
  "sitemap-dead",
  "broken",
  "not-in-sitemap",
  "orphans",
  "unreachable",
  "deep",
];

export function reachLabel(list: ReachList, deepFrom: number): string {
  switch (list) {
    case "sitemap-dead":
      return "Dead in sitemap";
    case "broken":
      return "Broken";
    case "not-in-sitemap":
      return "Not in sitemap";
    case "orphans":
      return "Orphans";
    case "unreachable":
      return "Unreachable";
    case "deep":
      return `${deepFrom}+ clicks deep`;
  }
}

export function reachHint(list: ReachList, deepFrom: number): string {
  switch (list) {
    case "sitemap-dead":
      return "The sitemap lists these pages, but they answer 404 or 410. Remove them from the sitemap or bring them back.";
    case "broken":
      return "Pages that answer 404 or 410. Links pointing at them lead nowhere.";
    case "not-in-sitemap":
      return "Live pages found by following links that the sitemap does not list.";
    case "orphans":
      return "Live pages no other page links to. Google can only find them through the sitemap.";
    case "unreachable":
      return "Pages that have links pointing at them, but only from pages the home page cannot reach.";
    case "deep":
      return `Live pages ${deepFrom} or more clicks from the home page. Pages buried this deep get crawled less and rank worse.`;
  }
}

export function reachHref(list: ReachList): string {
  return `/dashboard/technical-seo/reach/${list}`;
}
