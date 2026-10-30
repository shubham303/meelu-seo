import type { PromptChip } from "./lib";

export function opportunities(): PromptChip[] {
  return [
    {
      label: "Why do they link to competitors?",
      blurb: "Read what each site links to and the reason, so the ask fits.",
      prompt: [
        "For the top backlink opportunities of this website, read the page that links each competitor and tell me why it links there: a review, a list, a resource, a quote, a tool.",
        "For each one, say whether a real editor could plausibly link this website for the same reason, and which page on this website would deserve that link.",
        "Leave out the ones where the honest answer is no, and say how many you left out.",
      ].join(" "),
    },
    {
      label: "Sites that link to several competitors",
      blurb: "The domains already linking two or more rivals, strongest first.",
      prompt: [
        "List the backlink opportunities that link to two or more of my competitors, strongest domain first.",
        "For each, say what kind of page links them, and whether this website fits on it next to them.",
      ].join(" "),
    },
    {
      label: "Find unlinked mentions of my brand",
      blurb: "Pages that name you but do not link, from a web search.",
      prompt: [
        "Search the web for pages that mention this website's name or domain but do not link to it.",
        "Leave out this website's own pages, social profiles and pages that already link here.",
        "For each one, say where the mention sits and which page on this website the link should point to.",
      ].join(" "),
    },
    {
      label: "Clean up the list",
      blurb: "Sites to wave off as off-topic or not worth the ask, each with a reason.",
      prompt: [
        "Go through the backlink opportunities and suggest the ones I should dismiss: off-topic sites, directories with no editorial reason to link, and sites that only link a competitor for something this website does not offer.",
        "Give one line of reason for each. Dismiss only the ones I approve.",
      ].join(" "),
    },
  ];
}

export function yours(): PromptChip[] {
  return [
    {
      label: "How strong is my backlink profile?",
      blurb: "Linking sites, dofollow share and authority next to your competitors.",
      prompt: [
        "Compare this website's backlinks with those of the competitors whose backlinks were fetched: how many sites link to each, the share of dofollow links, and the domain rank of the linking sites.",
        "Say plainly where this website is behind, and which kinds of sites link the competitors but not us.",
      ].join(" "),
    },
    {
      label: "Which of my pages earn links?",
      blurb: "Your most linked pages and the anchors people use.",
      prompt: [
        "Tell me which pages on this website the backlinks point to, how many linking sites each has, and the anchor text people use.",
        "Name the pages that earn links and say what they have in common, and the important pages that earn none.",
      ].join(" "),
    },
  ];
}
