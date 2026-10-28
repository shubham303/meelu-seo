import type { PromptChip } from "./lib";

const SUGGEST_ONLY =
  "Suggest only. Never change the Business Profile, and never post anything. I decide what to change and make each change myself.";

const SCANS_COST =
  "Grid scans are expensive. Use the scans I already have. If a fresh scan would really help, name the one or two searches worth it with their cost and wait for my yes.";

export const SUGGEST_SEARCHES: PromptChip = {
  label: "Suggest searches to track",
  blurb: "Searches customers type into Google Maps, rated by how much each one matters.",
  prompt: [
    "Suggest the Google Maps searches this location should track, from my profile, my categories and services, and what people searched to find me.",
    "Rate each one high, medium or low with a one-line reason, show me the list, and save it only after I agree.",
    "Do not start any grid scan: grid scans are expensive and I pick them later.",
  ].join(" "),
};

const WHY_ABOVE: PromptChip = {
  label: "Why do others rank above me?",
  blurb: "What the businesses above you on the map have that your profile does not.",
  prompt: [
    "Look at my latest map scans and find the businesses that rank above me most often.",
    "Compare their profiles with mine: categories, services, hours, reviews and rating, and how far they are from the points where they win.",
    "Tell me which differences I can act on and which I cannot, such as distance. Base every point on the data, not on guesses.",
    SCANS_COST,
    SUGGEST_ONLY,
  ].join(" "),
};

const AUDIT_PROFILE: PromptChip = {
  label: "Audit my Business Profile",
  blurb: "Gaps in categories, services, hours and description, ranked by impact.",
  prompt: [
    "Audit my Business Profile: categories, services, description, hours, special hours, phone, website and profile status.",
    "Start from the open items in Needs a look, then compare my categories and services with the businesses above me in my scans.",
    "For each gap, give the exact value I should enter and why it matters, ranked by impact.",
    SUGGEST_ONLY,
  ].join(" "),
};

const WEAK_SPOTS: PromptChip = {
  label: "Where on the map am I weak?",
  blurb: "The areas and searches where you drop out of the top 3.",
  prompt: [
    "Read my latest map scans and tell me where on the grid I drop out of the top 3 or out of the top 20, for each search.",
    "Say which direction from the centre is weakest and who holds those points instead.",
    "Suggest what could help in those areas, such as a service area or a page for that part of town.",
    SCANS_COST,
    SUGGEST_ONLY,
  ].join(" "),
};

const PRAISE_COMPLAIN: PromptChip = {
  label: "What do customers praise and complain about?",
  blurb: "Themes across your reviews, with the reviews behind each one.",
  prompt: [
    "Read my reviews and group them by topic and sentiment.",
    "Tell me what customers praise most and what they complain about most, with a few short quotes for each, and how this changed over the last months.",
    "Suggest what I could change in the business or on my site for the top complaints.",
    SUGGEST_ONLY,
  ].join(" "),
};

export const DRAFT_REPLIES: PromptChip = {
  label: "Draft replies to unanswered reviews",
  blurb: "A short, personal draft for each review without a reply, low ratings first.",
  prompt: [
    "Draft a reply to each review that has no reply yet, starting with the 1 and 2 star reviews.",
    "Keep each reply short and personal: thank the reviewer, answer what they said, and for a complaint offer a way to sort it out. Do not stuff keywords into replies.",
    "Save the drafts so I can edit them. I post every reply in Google myself.",
    SUGGEST_ONLY,
  ].join(" "),
};

const MISSING_PAGES: PromptChip = {
  label: "Which services have no page on my site?",
  blurb: "Services on your profile that no page on your site covers.",
  prompt: [
    "Compare the services and categories on my Business Profile, and the searches I track, with the pages on my site.",
    "List the services that no page covers well, with the search each page would target and the existing pages that should link to it.",
    "Do not write the pages. Give me the list to decide.",
    SUGGEST_ONLY,
  ].join(" "),
};

const NAP_CHECK: PromptChip = {
  label: "Check my name, address and phone everywhere",
  blurb: "Whether your site and profile show the same business details.",
  prompt: [
    "Check that my business name, address and phone number match between my Business Profile and my website, including the footer, contact page and any structured data.",
    "List every mismatch with where you found it and the exact value that should be used.",
    SUGGEST_ONLY,
  ].join(" "),
};

const WHAT_CHANGED: PromptChip = {
  label: "What changed on my profile?",
  blurb: "Recent changes to the profile, and which ones Google made.",
  prompt: [
    "Read the change log of my Business Profile and tell me what changed recently, who made each change, and which of Google's edits I should check or undo.",
    "For each one, say what it could do to how I show on the map.",
    SUGGEST_ONLY,
  ].join(" "),
};

const SPAM_LISTINGS: PromptChip = {
  label: "Spot spam listings above me",
  blurb: "Businesses above you that look like fake or keyword-stuffed listings.",
  prompt: [
    "Look at the businesses that rank above me in my latest scans and point out any that look like spam: keywords stuffed into the name, no website, a category that does not fit, or many listings at one address.",
    "Give the evidence for each one so I can judge it and decide whether to report it in Google myself.",
    SCANS_COST,
    SUGGEST_ONLY,
  ].join(" "),
};

const MONTHLY_REPORT: PromptChip = {
  label: "Write my monthly local report",
  blurb: "Map rankings, calls, directions, reviews and profile changes for the month.",
  prompt: [
    "Write my monthly local report: how my map rankings moved, calls, directions and website clicks against the month before, new reviews and replies, profile changes, and the open items in Needs a look.",
    "End with the three things most worth my time next month.",
    SCANS_COST,
    SUGGEST_ONLY,
  ].join(" "),
};

export function ask(): PromptChip[] {
  return [
    WHY_ABOVE,
    AUDIT_PROFILE,
    WEAK_SPOTS,
    PRAISE_COMPLAIN,
    DRAFT_REPLIES,
    MISSING_PAGES,
    NAP_CHECK,
    WHAT_CHANGED,
    SPAM_LISTINGS,
    MONTHLY_REPORT,
  ];
}

export function overview(): PromptChip[] {
  return [SUGGEST_SEARCHES, ...ask()];
}

export function competitors(): PromptChip[] {
  return [WHY_ABOVE];
}

export function reviews(): PromptChip[] {
  return [DRAFT_REPLIES];
}

export function rankings(): PromptChip[] {
  return [SUGGEST_SEARCHES, WEAK_SPOTS];
}
