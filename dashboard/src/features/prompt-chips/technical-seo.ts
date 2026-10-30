import type { PromptChip } from "./lib";

const BROKEN: PromptChip = {
  label: "What is broken on the site?",
  prompt: [
    "Read the crawl status and tell me what is actually wrong with this site.",
    "Separate pages that returned 404 or 410 from pages that refused us with a 403 or failed to respond — those are different problems.",
    "For anything broken, say which pages link to it, so there is something to fix.",
  ].join(" "),
};

const SITEMAP: PromptChip = {
  label: "What is missing from the sitemap?",
  prompt: [
    "Tell me which pages the crawl found by following links that the sitemap does not list, and which sitemap URLs are dead.",
    "Say which of the unlisted pages look worth listing and which look like they should not be indexed at all.",
  ].join(" "),
};

const THIN: PromptChip = {
  label: "Which pages are thin?",
  prompt: [
    "Tell me which of the pages that have been read carry almost nothing — little text, no real answer on them.",
    "Read the handful that matter rather than every one, and for each say whether it should be written out, merged into a page that already covers it, or dropped.",
  ].join(" "),
};

export function technicalSeo(): PromptChip[] {
  return [
    {
      label: "What should I fix first?",
      prompt: [
        "Read the technical checks that are open on this website and tell me which ones are worth my time.",
        "Order them by what the problem actually costs this site, not by how many pages it touches, and name the pages behind each one.",
        "Say which are cosmetic so I can turn them down.",
      ].join(" "),
    },
    {
      label: "Explain this check",
      prompt: [
        "I will name one of the open checks. Explain what it is measuring, why it matters on a site like this one, and what a fix would look like on the pages it flagged.",
        "Read the pages it flagged before you answer — do not explain the check in the abstract.",
      ].join(" "),
    },
    {
      label: "What do crawlers miss without JavaScript?",
      prompt: [
        "Read the rendering findings on this website — the checks whose type is desktop or mobile, and the rendered-page records behind them for each device.",
        "Tell me which pages only show their content, links or tags after JavaScript runs, what differs between the desktop and the mobile render, what an AI crawler that never runs scripts actually sees, and whether the site as a whole depends on client-side rendering.",
        "If a device has not been rendered yet, say so and point me at the Desktop rendering or Mobile rendering tab on the Technical SEO screen.",
      ].join(" "),
    },
    BROKEN,
    SITEMAP,
    THIN,
    {
      label: "Export issues to your issue tracker",
      prompt: [
        "Export the open technical SEO issues on this website to my issue tracker.",
        "Load the issues desk and see which trackers are connected. If exactly one is connected, use it. If several are, ask me which one. If none is, give me the link to connect one and stop until I say it is done.",
        "If it is not obvious which repository, team or project the issues belong in, ask me.",
        "Plan one issue per kind of open check, not one per page. Each issue gets a clear title and a body with the severity, how many pages are affected, a few example URLs and what a fix looks like.",
        "Search the tracker for issues that already carry the same title and leave those out.",
        "Show me the full list with each title and body before you file anything, and file only the ones I approve, exactly as approved.",
      ].join(" "),
    },
  ];
}
