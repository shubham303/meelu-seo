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
      return "Your sitemap lists these pages, but they return 404 or 410. Remove them from the sitemap or bring them back.";
    case "broken":
      return "These pages return 404 or 410, so any link to them leads nowhere.";
    case "not-in-sitemap":
      return "Meelu found these live pages by following links, but your sitemap does not list them.";
    case "orphans":
      return "No other page links to these live pages, so Google can find them only through the sitemap.";
    case "unreachable":
      return "Other pages link to these pages, but no path from the home page reaches those other pages.";
    case "deep":
      return `These live pages are ${deepFrom} or more clicks from the home page. Google visits deep pages less often, and they also rank worse.`;
  }
}

export function reachHref(list: ReachList): string {
  return `/dashboard/site-health/reach/${list}`;
}
