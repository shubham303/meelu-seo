import type { PromptChip } from "./lib";

export function insights(): PromptChip[] {
  return [
    {
      label: "Which posts brought visitors?",
      blurb: "Each post next to the visits from its platform in the days after it.",
      prompt: [
        "Refresh the numbers of my recorded X and LinkedIn posts first.",
        "For each post, compare the sessions from that platform in Google Analytics on the post day and the two days after it with the same span before it, and the landing pages the post links to.",
        "Rank the posts by the visits they likely brought, say which ones sit too close together to tell apart, and say how much data the answer rests on.",
      ].join(" "),
    },
    {
      label: "X or LinkedIn — which works better?",
      blurb: "Engagement and site visits per post, platform against platform.",
      prompt: [
        "Compare my X and LinkedIn posts recorded in Meelu: engagement per post and the visits to the site each platform sent in the days after a post.",
        "Say which platform brings more visitors per post and which only brings engagement, and how many posts each answer rests on.",
      ].join(" "),
    },
    {
      label: "What kind of post resonates?",
      blurb: "Patterns across posts: topic, length, links, day and time.",
      prompt: [
        "Look at all my recorded posts and find what the ones with the most engagement and the most site visits have in common: topic, length, whether they link to the site, day of week and time of day.",
        "Give the patterns with the posts behind each, and call a pattern thin when it rests on a handful of posts.",
      ].join(" "),
    },
    {
      label: "Draft a post for a page",
      blurb: "A post for X or LinkedIn that points at one of your pages.",
      prompt: [
        "Help me write a post that sends people to one page on this website.",
        "Ask me which page and which platform, then draft it in my voice. Publish it only after I approve the exact text.",
      ].join(" "),
    },
  ];
}
