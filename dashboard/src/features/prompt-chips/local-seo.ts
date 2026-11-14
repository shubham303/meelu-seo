import type { PromptChip } from "./lib";

export function audits(): PromptChip[] {
  return [
    {
      label: "Audit my profile",
      blurb: "What is missing or different between the profile, the website and your social accounts.",
      prompt: [
        "Sync my Google Business Profile, then audit it against my website and my social accounts.",
        "Check that the business name, address, phone and hours match on the profile, the contact and footer pages and the site's structured data; that the profile links to a live page of the site; that the description, categories, hours and services are filled in; and that the social handles I use are linked from the site.",
        "Save one Local SEO suggestion per finding, with the evidence and the pages involved, and then summarise what you saved.",
      ].join(" "),
    },
    {
      label: "Suggest services to add",
      blurb: "Services people search for that the profile does not list yet, from keyword research.",
      prompt: [
        "Find the services this business should list on its Google Business Profile.",
        "Ground each one in demand: the searches the profile already shows for, Search Console queries, and keyword research with search volumes for my area.",
        "For each service say the keyword and its evidence, whether a page on my site covers it, and save it as a Local SEO suggestion. Do not change the profile.",
      ].join(" "),
    },
    {
      label: "Draft replies to reviews",
      blurb: "A reply draft for every unanswered review, for you to edit and post.",
      prompt: [
        "Sync my reviews, then draft a reply for every review that has none, in my voice.",
        "Thank the reviewer by name, answer what they said, and for a complaint apologise once and offer a way to talk offline.",
        "Save them as drafts only; I will post them from the Reviews tab.",
      ].join(" "),
    },
    {
      label: "Plan this month's posts",
      blurb: "Four profile updates grounded in your services, pages and what people search.",
      prompt: [
        "Plan four Google Business Profile posts for the coming month, one a week.",
        "Base them on my services, my site's pages, the searches the profile shows for, and what recent reviews praise.",
        "Show me each draft with a button and a link to the right page. Publish one only after I approve its exact text.",
      ].join(" "),
    },
  ];
}

export function insights(): PromptChip[] {
  return [
    {
      label: "How is my profile doing?",
      blurb: "Views, calls, directions and website clicks over time, and what moved them.",
      prompt: [
        "Sync my profile, then compare the last 30 days of profile views, calls, direction requests and website clicks with the 30 days before.",
        "Point at profile changes, posts and reviews that line up with the moves, and say how sure you can be.",
      ].join(" "),
    },
    {
      label: "What do reviews say?",
      blurb: "The topics customers praise and complain about, with the reviews behind each.",
      prompt: [
        "Read all my Google reviews and group what customers praise and complain about.",
        "Give each topic with how many reviews mention it and a short quote, and suggest what to fix or highlight on the profile and the site.",
      ].join(" "),
    },
  ];
}
