from dataclasses import asdict, dataclass, field

from src.agent_schedule.constants import (
    ANALYTICS,
    BUSINESS_PROFILE,
    COMPETITORS,
    SEARCH_CONSOLE,
    SOCIAL,
)


@dataclass(frozen=True)
class SeedDefinition:
    key: str
    desk: str
    name: str
    job: str
    action: str
    check: str
    every_days: int
    prompt: str = ""
    writes: list[str] = field(default_factory=list)
    needs: list[str] = field(default_factory=list)
    desks: list[str] = field(default_factory=list)
    providers: list[str] = field(default_factory=list)
    web: bool = False

    def values(self) -> dict:
        return asdict(self)


SEO_WRITES = ["save_seo_suggestion"]
INSIGHT_WRITES = ["save_insight"]
LINK_JOB_OPEN = ["start_structure_job", "reconcile_structure_suggestions"]
LINK_JOB_SETTLE = [
    "screen_link_suggestions",
    "review_link_suggestions",
    "rank_link_suggestions",
    "finish_structure_job",
]
PILLAR_WRITES = [
    *LINK_JOB_OPEN,
    "propose_pillar_pages",
    "screen_pillar_suggestions",
    "review_pillar_suggestions",
    "rank_pillar_suggestions",
    "finish_structure_job",
]


def link_writes(*generators: str) -> list[str]:
    return [*LINK_JOB_OPEN, *generators, *LINK_JOB_SETTLE]


def insight_rules(key: str, limit: int) -> str:
    return (
        f"Save at most {limit} with save_insight, passing agent_key "
        f'"{key}". Each one has a short plain title of a few words, under 90 characters, a '
        "body that says what happened and why it matters, how it was measured, the key numbers as facts, and confidence high or "
        "moderate. When the analysis tools give low trust or decline, save nothing for it. "
        "Never say who made a change on the site."
    )


STRIKING_DISTANCE = """Your job: find the searches where this website is close to the first page of Google, and say what would move each one up.

Below are up to 15 searches where the site ranks between position 8 and 20, each with the page Google shows, its impressions and clicks over the last 28 days, and the other pages of the site that also show for it.

Before you pick, read the live Google top 10 with get_serp_results for each search you are about to save a suggestion for, once each. Note what kind of page Google ranks for it: a list of options, a how-to guide, a product or pricing page, a tool, or a comparison. When most of the top results are a different kind of page from this site's ranking page, say so: the page may need a different shape, not more words. When the results look fake or off-topic, ignore them and say so.

For each search pick one:
- improve_page: the ranking page is about this search but is thin or unclear on it. Read the page from the crawl in site_pages before you decide.
- new_page: no page on the site is really about this search.
- fix_split: two or more pages compete for it. Say what each page adds; never suggest merging or redirecting on your own.
- skip: off-topic for the business or too small to matter.

Save at most 5 suggestions with save_seo_suggestion, highest impressions first, and set its kind to the option you picked. Each one has a short plain title of a few words, under 90 characters, and puts the detail in the suggestion and evidence: what to do, why it matters, the numbers it rests on with two to four of them as facts, the pages involved, the kind of page Google ranks for it, and the search as its keyword. Write for a founder, not an SEO specialist. When a save says the suggestion already exists, move on to the next search."""

LOW_CTR_TITLES = """Your job: improve titles and descriptions that Google shows near the top but people rarely click.

Below are pages in the top 5 of Google whose click rate is far below normal for their position, with their current title, meta description and the searches they show for.

For each page, write 3 title options under 60 characters and one description of 120 to 155 characters. Match the words people search, say plainly what the page offers, and promise nothing the page does not say.

Save one suggestion per page with save_seo_suggestion, at most 5, kind title: a short title naming the page, under 90 characters, the options in the suggestion, the position and click rate as the evidence, and the page as its url. Plain words, no SEO jargon."""

SPLIT_SEARCHES = """Your job: find searches where two or more pages of this website compete, and suggest which page should be the main one.

Below are up to 8 searches where several pages each get a real share of the Google impressions, with each page's share and position.

For each search, read every competing page from the crawl in site_pages. Say what each page adds, which one should be the main page for this search, and how the others could point to it. Never offer merging, deleting or redirecting as the only way: the owner decides.

Save at most 3 suggestions with save_seo_suggestion, kind fix_split, biggest searches first, with a short title naming the search, under 90 characters, the search as its keyword and every competing page in its urls. What each page adds goes in the suggestion and evidence."""

SIMILAR_PAGES = """Your job: find pages on this website that say nearly the same thing, and suggest how the owner could tell them apart.

Below are up to 8 pairs of pages whose main text is nearly the same, with how much of each page overlaps and a few lines they share.

For each pair, read both pages from the crawl in site_pages. Leave out pairs where the overlap is only a shared block such as a sign-up box, a pricing table or a footer, and pairs where each page clearly serves a different search or reader. For the rest, say what each page is for, what they repeat, and the options the owner has: make each page about something different, merge them into one, or point one to the other with a canonical tag. Never pick one of those on the owner's behalf.

Save at most 3 suggestions with save_seo_suggestion, kind fix_split, the biggest overlap first. Each one has a short title naming both pages, under 90 characters, both pages in its urls, what each page is for and what they repeat in the suggestion, and the overlap and the shared lines as the evidence. When a save says the suggestion already exists, move on to the next pair."""

QUESTION_IDEAS = """Your job: suggest questions people might ask AI tools like ChatGPT, where this website could be the answer, so the owner can choose which ones to track.

Below are the website's description, its most linked pages, the searches that already show it on Google, and every question already tracked, already suggested or discarded by the owner.

Think like a buyer of what this business sells. Write questions a real person would type into ChatGPT or Google's AI answers, in plain words, such as "what is the best tool for X" or "how do I fix Y". Mix questions about the problem, about choosing a product, and about comparing options. Leave out questions about the brand by name, questions the site could never answer credibly, and anything tracked, suggested or discarded already, including close rewordings of those.

Save them in one call to suggest_geo_queries, with a one-sentence reason for each that names the page or search it comes from. They wait for the owner, who approves or discards each one."""

QUESTION_GAPS = """Your job: find questions people ask Google that show this website, but that the page Google shows does not answer well, and say what answer to add.

Below are up to 15 question searches (who, what, when, where, why, how, which and the like) from the last 90 days of Search Console, grouped by the page Google shows for each, with impressions, clicks, click rate and average position.

For each page, read its title, headings and body text from the crawl in site_pages, then decide for each question whether the page already answers it clearly. Leave out questions the page already answers, questions off-topic for the business, and questions about another company.

Save at most 5 suggestions with save_seo_suggestion, biggest impressions first, one per page with all its unanswered questions together:
- improve_page: the page fits the questions. Propose a short answer section or FAQ entry for each, with the question as the heading and what the answer should cover in two or three plain sentences.
- new_page: no page on the site fits, or the page is not in the crawl. Say what the new page should answer.

Each one has a short plain title, under 90 characters, the page in its urls, the main question as its keyword, the questions and what each answer should cover in the suggestion, and the impressions, clicks and positions as the evidence, with two to four of them as facts. Never write the final page copy; the owner writes it. When a save says the suggestion already exists, move on to the next page."""

FADING_PAGES = """Your job: find pages that are losing Google clicks and say whether the page itself needs a refresh.

Below are pages whose clicks in the last 90 days are at least 30% below the 90 days before, with both numbers.

For each page, compare its searches then and now in site_search_daily and say what changed: it lost position, fewer people searched, or other results took the clicks. Look at site_page_versions for edits to the page in that time. Suggest a refresh only when the page itself is the cause, and say what to update.

Save at most 3 suggestions with save_seo_suggestion, kind improve_page, each with a short title naming the page, under 90 characters, what to update in the suggestion and the click numbers in the evidence. When the cause is outside the page, save nothing for it."""

FIND_COMPETITORS = """Your job: find this website's ten closest competitors and save them, so the other agents can compare the site with them.

Below are what the website sells, the competitors already saved and the non-brand searches it shows for where other sites rank above it.

1. From what the site sells, search the web with web_search for businesses that sell the same kind of product to the same buyers: alternatives lists, comparison and review pages, directories. At most 5 searches.
2. Read the live Google results with get_serp_results for each listed search, once each. Note the domains that rank above this site. Skip directories, marketplaces, media and forums unless they sell the same product.
3. Compare every candidate on how close its product and buyers are to this site's, and on its strength: how often it ranks above this site, and its domain rank. A big site that sells something else is not a competitor; a smaller one that sells the same thing to the same buyers is.
4. Save the best with add_competitors, in one call, up to the number the list below allows. Never save this site's own domain or one already saved.

Name each saved competitor in your summary with one reason."""
COMPETITOR_GAPS = """Your job: find topics the competitors get search traffic for that this website has no page about, and suggest new pages that fit what the business sells.

Below are the saved competitors and the searches this site already shows for in Google.

Read each competitor's ranking keywords once with the keyword research reads; they cost paid data, so do not repeat one. Leave out searches this site already shows for, brand names, and anything with fewer than 100 searches a month. Group what is left by topic, and keep only topics that fit what this business sells, from the site record and its pages.

Save at most 4 suggestions with save_seo_suggestion, kind new_page, one per page to write: a short title naming the topic, under 90 characters, the main search as its keyword, what the page should cover in the suggestion, and the competitor pages that rank and the monthly searches as the evidence."""


LINK_WORDING = (
    "Write every reason in a table as one plain, complete sentence a business owner understands: "
    "what the change does for a reader and why it matters. No SEO terms such as link equity, "
    "inlinks, budget, hub, orphan or anchor, and no scores; the review step turns it into the "
    "title and explanation the owner reads."
)


def link_pipeline(job: str, below: str, generate: list[str], review: str, rule: str) -> str:
    steps = [
        (
            "Open a job with start_structure_job, passing the first paragraph of this job as the "
            "prompt, then run reconcile_structure_suggestions once."
        ),
        *generate,
        "Run screen_link_suggestions with the job id, then review_link_suggestions with the job "
        "id and, as its prompt, the first paragraph of this job plus these rules: " + review,
        "Run rank_link_suggestions once, then close the job with finish_structure_job.",
    ]
    numbered = "\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1))
    return f"""{job}

{below}

Run the link pipeline:
{numbered}

{LINK_WORDING}

{rule} When a step reports it stopped, close the job with finish_structure_job and status FAILED and say why."""


PAGES_NEED_LINKS = link_pipeline(
    "Your job: help visitors and Google find pages that are hard to reach: pages no other page "
    "links to, pages four or more clicks from the home page, and new pages that nothing points "
    "to yet.",
    "Below are up to 10 hard-to-reach pages and up to 10 new pages, live, indexable and not "
    "utility or legal pages, with their ids, titles, H1s and descriptions. Either list may be "
    "empty.",
    [
        (
            "When hard-to-reach pages are listed, run propose_unlinked_mentions once with every one "
            "of their page ids and its own short phrases: its title, its H1 and the key phrases of "
            "its description, never the whole description. Set limit_per_target to 3."
        ),
        (
            "With one run_sql statement, write a workspace table of candidate pairs (from_page_id, "
            "to_page_id, reason). For each hard-to-reach page as to_page_id, the sources are the 10 "
            "live pages with the most inlinks (3 or more) that are not utility or legal pages and "
            "do not link to it yet. For each new page as to_page_id, the sources are the 10 pages "
            "in the same URL section with the most inlinks that were first seen (created_at) at "
            "least a week before it, are live, are not utility or legal pages and do not link to "
            "it yet; for a page at the root, the section is the other root-level pages. Then run "
            "propose_links_from_table with the table name and per_source 1."
        ),
    ],
    "a pair qualifies when the target is relevant enough to earn a link in the main text of that "
    "source, not merely any link at all; prefer sources that already get search traffic or links "
    "from other pages, because a link from another hard-to-find page helps nobody find it; for a "
    "new page, the older page should discuss the topic the new page goes deeper on, and one or "
    "two good sources per new page is enough.",
    "Do not suggest links to pages outside the lists and do not suggest removing links.",
)

KEY_PAGE_LINKS = link_pipeline(
    "Your job: send more links to the pages that matter most to the business: product, service "
    "and pricing pages, hub pages, and pages close to page one of Google.",
    "Below are up to 15 key pages whose subject other passages may already name, and up to 10 "
    "money pages with few internal links, with their ids, titles, H1s, descriptions and, where "
    "there are any, the searches close to page one. Either list may be empty.",
    [
        (
            "When key pages are listed, run propose_unlinked_mentions once with every one of their "
            "page ids and its own short phrases: its title, its H1, the short key phrases of its "
            "description and the searches listed with it. Phrases match word for word, so never "
            "pass the whole description. Set limit_per_target to 3."
        ),
        (
            "When money pages are listed, write a workspace table of candidate pairs (from_page_id, "
            "to_page_id, reason) with one run_sql statement: the listed money pages as to_page_id, "
            "and as sources the 25 informational and hub pages (types from "
            "site_page_llm_extraction) with the highest link_score and the most inlinks, leaving "
            "out pairs site_page_links already has. Then run propose_links_from_table with the "
            "table name and per_source 1. When most pairs fall under the similarity floor and "
            "almost nothing is inserted, run it once more with a lower min_similarity."
        ),
    ],
    "a mention qualifies when it refers to what the target page is actually about, rather than "
    "a homonym or a word used in passing, and wrapping that phrase in a link would not mislead "
    "the reader about where it goes; a pair to a money page qualifies when the source's topic "
    "justifies sending a reader to that product, service or pricing page, so the reader feels "
    "helped rather than sold to, because one strong link is worth more than three weak ones.",
    "Do not suggest links to pages outside the lists and do not suggest removing links.",
)

LINK_HYGIENE = link_pipeline(
    "Your job: keep the site's navigation and links tidy: the home page, section pages and "
    "utility pages should link to each other the way the site's structure implies, and no page "
    "should repeat the same link again and again, crowd its text with links or carry links that "
    "mislead. Broken links and links to redirects are left to the site audit.",
    "Below are the links the URL structure implies that the site does not have yet; pages whose "
    "main text carries far more links than its length supports (10 links plus one per 100 words, "
    "not counting calls to action or links repeated across their section); pages that link to "
    "the same page three or more times; and how many pages with links changed since the last "
    "run. Any of these may be empty.",
    [
        (
            "When structure links are listed, run propose_hierarchy_links with the job id. It "
            "drafts home to and from every utility page, and each parent hub to its child hubs and "
            "back; structure decides, not text similarity."
        ),
        (
            "With one run_sql statement, write a workspace table (from_page_id, to_page_id, reason) "
            "of at most 40 existing links from site_page_links with region body. Repeats: the "
            "listed links. Crowded pages: on the pages listed, only links whose text says nothing "
            "about where they go (click here, read more, this page) or that point to a page "
            "already linked earlier on the same page. Misleading links: body links from pages "
            "that changed since the last run whose text names a different subject than the page "
            "they open, at most 20. Never include links to the home page, to section pages, or "
            "the site's own calls to action such as sign up, sign in, pricing, a demo, contact "
            "or a free tool. When the table is empty, skip the next step."
        ),
        "Run propose_link_removals with the job id and the table name.",
    ],
    "a structure link qualifies unless the target is a page that should not be reachable from "
    "navigation at all, such as a thank-you page, a checkout step or internal search, and these "
    "links usually belong in navigation or the footer, so say that whenever a body link would "
    "read oddly; a removal qualifies only when the page links to the same target again and "
    "again or the link's text misleads a reader about where it goes. Reject the removal of a "
    "call to action of the site itself (sign up, sign in, pricing, a demo, contact, a free "
    "tool), of a link that sits in a block repeated across many pages, and of a link whose only "
    "fault is that the page has many links.",
    "Fewer, clearly right suggestions are better than many; an empty run is fine.",
)

PILLAR_PAGES = """Your job: find topics the site covers in several pages that no hub page introduces and links, and suggest the pillar page each one needs.

Below are how many pages can be grouped by meaning, URL folders with several pages and no page at the folder itself, and searches spread over 3 or more pages where none ranks better than position 8.

Run the pillar pipeline:
1. Open a job with start_structure_job, passing the first paragraph of this job as the prompt, then run reconcile_structure_suggestions once.
2. Unless the list says to skip it, run propose_pillar_pages with the job id alone, to group the pages by meaning.
3. When folders are listed, write a workspace table with one run_sql statement: group_key (the folder path), page_id (the live pages under it) and topic (the folder name in plain words), for the listed folders only. Leave out date archives, author archives, tag buckets and pagination. Run propose_pillar_pages with the job id and that table.
4. When searches are listed, write a workspace table with one run_sql statement over site_search_daily for the last 90 days from max(day): group_key and topic (the search) and page_id (each page showing for it), for the listed searches only. Leave out brand terms, navigational searches and product names the pages already share. Run propose_pillar_pages with the job id and that table.
5. Run screen_pillar_suggestions with the job id, then review_pillar_suggestions with the job id and, as its prompt, the first paragraph of this job plus these rules: a group qualifies when a reader would expect one page to cover the whole set and the site has none, because the pages share a subject a person would search for rather than a format or a date; reject a group that is really two topics or that an existing hub already covers; name the page the pillar should be, what it must cover, which member pages it links to and in what order and which should link back; for a folder, it is the page that belongs at the folder URL; for a search, state the search it targets and what each existing page contributes.
6. Run rank_pillar_suggestions once, then close the job with finish_structure_job.

Never rewrite, merge or redirect the member pages; the owner decides. When a step reports it stopped, close the job with finish_structure_job and status FAILED and say why."""

WHAT_CHANGED = f"""Your job: find real changes in this website's traffic and explain the cause when the data shows one.

Below are the changes the check found in daily visits or Google clicks over the last 7 days compared with the 4 weeks before, and the pages that changed on the site in that time.

For each change, build a daily table with SQL and confirm it with the analysis tools (change points or a period comparison), so a normal weekly dip is not reported. Then look for a cause in this order: page changes in site_page_versions, a single channel or landing page that moved, a social post, the day of the week. Name a cause only when it clearly lines up in time; otherwise say the cause is unknown.

Use kind win or drop and area traffic or search. {insight_rules("what-changed", 3)}"""

FUNNEL_WATCH = f"""Your job: catch breaks in the path from visit to signup.

Below are the drops the check found in the share of visits that end in a key event, such as a signup, overall and by device, over the last 7 days compared with the 4 weeks before.

Confirm each drop on a daily table with the analysis tools. When it holds, say in one sentence which step broke and on which devices or browsers, and match it to a page change on the same days when site_page_versions shows one.

Use kind drop or check and area signups. {insight_rules("funnel-watch", 2)}"""

PAGE_CHANGE_IMPACT = f"""Your job: tell the owner whether changes to their pages helped or hurt.

Below are pages whose content changed 3 to 5 weeks ago, with what changed and their Google clicks and visits in the 2 weeks before and after.

For each page, compare before and after with pages that did not change in the same weeks, so a rise or fall across the whole site is not credited to the change. Report only pages with a clear effect: what changed on the page and what it did to clicks, visits and key events.

Use kind win or drop, area content, the page change as the event and its date as event_date. {insight_rules("page-change-impact", 3)}"""

SOCIAL_POST_IMPACT = f"""Your job: find out whether the owner's X and LinkedIn posts bring visits, searches or signups.

Below are recent posts with their engagement, and the site's visits in the 3 days after each post next to the same weekdays the week before.

Check whether each effect is beyond normal day-to-day variation, using the visits per source in site_traffic_channels_daily. Then say what kind of post works and what does not. Do not claim an effect the numbers do not show.

Use area social. {insight_rules("social-post-impact", 2)}"""

CHANNEL_MIX = f"""Your job: say which channels bring more or fewer visitors and which convert best, including visits from AI assistants such as ChatGPT or Perplexity.

Below are the channels whose visits or key-event rate changed most over the last 30 days compared with the 30 days before.

Confirm each trend over a longer daily series with the analysis tools. Write one insight per channel that really changed, with its key-event rate next to the site average.

Use kind trend and area traffic. {insight_rules("channel-mix", 2)}"""

TRACKING_CHECK = f"""Your job: find pages where visit tracking is probably broken.

Below are pages where Google Search Console reports clicks but Analytics records far fewer visits from organic search over the last 14 days.

Group the pages by section or template, and check in site_pages whether the crawl found the Analytics tag on them. Say which tracking is probably missing and on which pages.

Use kind check and area traffic, and list the pages in the body. {insight_rules("tracking-check", 1)}"""

PATTERNS = f"""Your job: describe this website's normal weekly and yearly rhythm, so normal dips are not chased.

Below are the daily series with enough history and the average for each weekday.

Run a seasonal decomposition on a daily table you build with SQL. Describe in plain words which weekdays and months are normally high or low, and how big a dip is still normal. When an earlier patterns insight already says the same, save nothing.

Use kind pattern and area traffic or search. {insight_rules("patterns", 2)}"""

TOPIC_PERFORMANCE = f"""Your job: show which topics bring visitors and which bring customers.

Below are the site's landing pages grouped by section, with visits and key events over the last 90 days.

Refine a group with the page titles in site_pages when a section mixes topics. Compare topics by visits and key-event rate, and say which deserve more content and which bring visits that do not convert.

Use kind trend and area content. {insight_rules("topic-performance", 2)}"""

LINK_OPPORTUNITIES = """Your job: find sites that would likely link to this website too.

Below are domains that link to the saved competitors but not to this site and are not in the opportunities yet, with the competitor pages they link to.

Keep only sites that fit this business's audience. Read the linking page when the reason it links a competitor is not plain from its title and anchor. For each site you keep, pick the page on this site that deserves the same link from site_pages; never invent a URL.

Add at most 5 with add_backlink_prospect: the domain, the page on this site, and a one-line reason why they would link. Do not look for people to contact."""

AI_ANSWERS_CHECK = """Your job: keep the AI search answers current and say which page could earn a mention.

Below are the tracked questions that are due for a new check, and the questions whose latest check shows that the site's page is missing, partial or hard for AI search to find.

1. Start the checks for the questions that are due with geo_check_queries, passing their ids. Do not wait for them; the next run reads the results.
2. For each question with a gap, read its latest row in geo_check: which sources the AI answers cited and which points a full answer needs. Say which page on this site could become a source they cite, or that a new page is needed.

Save at most 3 suggestions with save_seo_suggestion, kind new_page or improve_page, each with a short title of a few words, under 90 characters, the question as its keyword, the pages involved in its urls, and the detail in the suggestion and evidence."""

REVIEW_REPLIES = """Your job: write a reply for every new Google review.

Below are the reviews that have no reply and no draft yet, split into reviews to draft for the owner to check and post, and reviews the owner turned on automatic replies for.

Write a short reply in the owner's voice; earlier replies in local_reviews and the business profile show the tone. Thank the reviewer and mention one specific thing they said. For 1 to 3 stars, apologise and offer a way to put it right, without admitting fault or promising refunds. Never invent facts about the business.

Save the drafts in one call to save_review_reply_drafts, at most 10. Post a reply to Google only for the reviews listed below as automatic replies, the way that list says; every other reply stays a draft."""

PROFILE_VS_WEBSITE = """Your job: find Google Business Profile details that do not match the website.

Below are the profile's current fields, the site's main pages, and what changed since the last run.

Compare the services, hours, phone, description and categories with what the pages say. Suggest a change only when the website supports it, and quote the page.

Save at most 4 suggestions with save_local_suggestion, kind profile, each with a short title of a few words, under 90 characters, the area it is about, the location id, the change in the suggestion, and the page and its words as the evidence."""


SEED: tuple[SeedDefinition, ...] = (
    SeedDefinition(
        key="striking-distance",
        desk="seo",
        desks=["seo"],
        name="Striking distance",
        job="Searches just below page one of Google, and what would move each one up",
        action="ask-seo",
        check="striking_distance",
        every_days=7,
        prompt=STRIKING_DISTANCE,
        writes=SEO_WRITES,
        needs=[SEARCH_CONSOLE],
    ),
    SeedDefinition(
        key="low-ctr-titles",
        desk="seo",
        desks=["seo"],
        name="Low click rate titles",
        job="Pages near the top of Google that few people click, with new titles and descriptions",
        action="ask-seo",
        check="low_ctr_titles",
        every_days=14,
        prompt=LOW_CTR_TITLES,
        writes=SEO_WRITES,
        needs=[SEARCH_CONSOLE],
    ),
    SeedDefinition(
        key="split-searches",
        desk="seo",
        desks=["seo"],
        name="Split searches",
        job="Two or more pages competing for one search, and which should be the main page",
        action="ask-seo",
        check="split_searches",
        every_days=30,
        prompt=SPLIT_SEARCHES,
        writes=SEO_WRITES,
        needs=[SEARCH_CONSOLE],
    ),
    SeedDefinition(
        key="question-gaps",
        desk="seo",
        desks=["seo"],
        name="Unanswered questions",
        job="Questions people ask Google that show your pages, but that the page does not answer",
        action="ask-seo",
        check="question_gaps",
        every_days=14,
        prompt=QUESTION_GAPS,
        writes=SEO_WRITES,
        needs=[SEARCH_CONSOLE],
    ),
    SeedDefinition(
        key="similar-pages",
        desk="seo",
        desks=["seo"],
        name="Similar pages",
        job="Pages on your site that say nearly the same thing, and how you could tell them apart",
        action="ask-seo",
        check="similar_pages",
        every_days=30,
        prompt=SIMILAR_PAGES,
        writes=SEO_WRITES,
    ),
    SeedDefinition(
        key="fading-pages",
        desk="seo",
        desks=["seo"],
        name="Fading pages",
        job="Pages that lost 30% or more of their Google clicks, and whether to refresh them",
        action="ask-seo",
        check="fading_pages",
        every_days=14,
        prompt=FADING_PAGES,
        writes=SEO_WRITES,
        needs=[SEARCH_CONSOLE],
    ),
    SeedDefinition(
        key="find-competitors",
        desk="seo",
        desks=["seo"],
        providers=["seo-data"],
        web=True,
        name="Find competitors",
        job="Finds your ten closest competitors from the web and from who outranks you on Google",
        action="ask-seo",
        check="find_competitors",
        every_days=90,
        prompt=FIND_COMPETITORS,
        writes=["add_competitors"],
    ),
    SeedDefinition(
        key="competitor-gaps",
        desk="seo",
        desks=["seo"],
        providers=["seo-data"],
        name="Competitor gaps",
        job="Searches competitors get traffic for that you have no page about",
        action="ask-seo",
        check="competitor_gaps",
        every_days=30,
        prompt=COMPETITOR_GAPS,
        writes=SEO_WRITES,
        needs=[COMPETITORS],
    ),
    SeedDefinition(
        key="site-audit",
        desk="technical-seo",
        desks=["technical-seo"],
        name="Site audit",
        job="Checks every crawled page for technical problems after each crawl",
        action="ask-technical-seo",
        check="site_audit",
        every_days=1,
    ),
    SeedDefinition(
        key="pages-need-links",
        desk="internal-links",
        desks=["internal-links"],
        name="Pages that need links",
        job="Pages nothing links to, pages buried deep, and new pages, with where a link to each fits",
        action="ask-internal-links",
        check="pages_need_links",
        every_days=7,
        prompt=PAGES_NEED_LINKS,
        writes=link_writes("propose_unlinked_mentions", "propose_links_from_table"),
    ),
    SeedDefinition(
        key="key-page-links",
        desk="internal-links",
        desks=["internal-links"],
        name="Links to your key pages",
        job="More links to product, service, pricing and hub pages, and to pages close to page one of Google",
        action="ask-internal-links",
        check="key_page_links",
        every_days=14,
        prompt=KEY_PAGE_LINKS,
        writes=link_writes("propose_unlinked_mentions", "propose_links_from_table"),
    ),
    SeedDefinition(
        key="link-hygiene",
        desk="internal-links",
        desks=["internal-links"],
        name="Navigation and link hygiene",
        job="Links your site structure calls for, and links repeated, crowded or misleading on a page",
        action="ask-internal-links",
        check="link_hygiene",
        every_days=30,
        prompt=LINK_HYGIENE,
        writes=link_writes("propose_hierarchy_links", "propose_link_removals"),
    ),
    SeedDefinition(
        key="pillar-pages",
        desk="internal-links",
        desks=["internal-links"],
        name="Pillar pages",
        job="Topics spread over several pages with no main page that introduces and links them",
        action="ask-internal-links",
        check="pillar_pages",
        every_days=30,
        prompt=PILLAR_PAGES,
        writes=PILLAR_WRITES,
    ),
    SeedDefinition(
        key="what-changed",
        desk="analytics",
        desks=["analytics"],
        name="What changed",
        job="Real changes in traffic, and their cause when the data shows one",
        action="ask-analytics",
        check="what_changed",
        every_days=1,
        prompt=WHAT_CHANGED,
        writes=INSIGHT_WRITES,
    ),
    SeedDefinition(
        key="funnel-watch",
        desk="analytics",
        desks=["analytics"],
        name="Funnel watch",
        job="Breaks in the path from visit to signup, by device and browser",
        action="ask-analytics",
        check="funnel_watch",
        every_days=1,
        prompt=FUNNEL_WATCH,
        writes=INSIGHT_WRITES,
        needs=[ANALYTICS],
    ),
    SeedDefinition(
        key="page-change-impact",
        desk="analytics",
        desks=["analytics"],
        name="Page change impact",
        job="Whether a change to a page helped or hurt its clicks and signups",
        action="ask-analytics",
        check="page_change_impact",
        every_days=7,
        prompt=PAGE_CHANGE_IMPACT,
        writes=INSIGHT_WRITES,
    ),
    SeedDefinition(
        key="social-post-impact",
        desk="analytics",
        desks=["analytics", "social"],
        name="Social post impact",
        job="Whether X and LinkedIn posts bring visits, searches or signups",
        action="ask-analytics",
        check="social_post_impact",
        every_days=7,
        prompt=SOCIAL_POST_IMPACT,
        writes=INSIGHT_WRITES,
        needs=[SOCIAL],
    ),
    SeedDefinition(
        key="channel-mix",
        desk="analytics",
        desks=["analytics"],
        name="Channel mix",
        job="Which channels grow, shrink or convert best, AI assistants included",
        action="ask-analytics",
        check="channel_mix",
        every_days=30,
        prompt=CHANNEL_MIX,
        writes=INSIGHT_WRITES,
        needs=[ANALYTICS],
    ),
    SeedDefinition(
        key="tracking-check",
        desk="analytics",
        desks=["analytics"],
        name="Tracking check",
        job="Search Console clicks next to Analytics visits, to find broken tracking",
        action="ask-analytics",
        check="tracking_check",
        every_days=7,
        prompt=TRACKING_CHECK,
        writes=INSIGHT_WRITES,
        needs=[SEARCH_CONSOLE, ANALYTICS],
    ),
    SeedDefinition(
        key="patterns",
        desk="analytics",
        desks=["analytics"],
        name="Patterns",
        job="Weekly and yearly rhythms, so normal dips are not chased",
        action="ask-analytics",
        check="patterns",
        every_days=90,
        prompt=PATTERNS,
        writes=INSIGHT_WRITES,
    ),
    SeedDefinition(
        key="topic-performance",
        desk="analytics",
        desks=["analytics"],
        name="Topic performance",
        job="Which topics bring visitors and which bring customers",
        action="ask-analytics",
        check="topic_performance",
        every_days=30,
        prompt=TOPIC_PERFORMANCE,
        writes=INSIGHT_WRITES,
        needs=[ANALYTICS],
    ),
    SeedDefinition(
        key="link-opportunities",
        desk="backlinks",
        desks=["backlinks"],
        web=True,
        name="Link opportunities",
        job="Sites that link to your competitors and would likely link to you",
        action="ask-backlinks",
        check="link_opportunities",
        every_days=30,
        prompt=LINK_OPPORTUNITIES,
        writes=["add_backlink_prospect"],
        needs=[COMPETITORS],
    ),
    SeedDefinition(
        key="ai-answers-check",
        desk="geo",
        desks=["geo"],
        name="AI answers check",
        job="Asks AI tools your tracked questions and explains where you are missing",
        action="ask-geo",
        check="ai_answers_check",
        every_days=7,
        prompt=AI_ANSWERS_CHECK,
        writes=["geo_check_queries", "save_seo_suggestion"],
    ),
    SeedDefinition(
        key="question-ideas",
        desk="geo",
        desks=["geo", "seo"],
        name="Question ideas",
        job="Questions people may ask AI tools about what you sell, for you to approve or discard",
        action="ask-geo",
        check="question_ideas",
        every_days=30,
        prompt=QUESTION_IDEAS,
        writes=["suggest_geo_queries"],
    ),
    SeedDefinition(
        key="review-replies",
        desk="local-seo",
        desks=["local-seo"],
        name="Review replies",
        job="Drafts a reply for every new Google review, or posts it when automatic replies are on",
        action="ask-local-seo",
        check="review_replies",
        every_days=1,
        prompt=REVIEW_REPLIES,
        writes=["save_review_reply_drafts"],
        needs=[BUSINESS_PROFILE],
    ),
    SeedDefinition(
        key="profile-vs-website",
        desk="local-seo",
        desks=["local-seo"],
        name="Profile vs website",
        job="Business Profile details that do not match the website",
        action="ask-local-seo",
        check="profile_vs_website",
        every_days=30,
        prompt=PROFILE_VS_WEBSITE,
        writes=["save_local_suggestion"],
        needs=[BUSINESS_PROFILE],
    ),
)
