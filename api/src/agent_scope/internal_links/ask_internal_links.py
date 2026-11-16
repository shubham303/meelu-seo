from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.lib import AgentScope, desk_guides, desk_tables
from src.seo.site_search.models.site_search_daily import SiteSearchDaily
from src.seo.site_search.models.site_search_page_daily import SiteSearchPageDaily
from src.site_pages.models.site_chunk import SiteChunk
from src.site_pages.models.site_page import SitePage
from src.site_pages.models.site_page_link import SitePageLink
from src.site_pages.models.site_page_llm_extraction import SitePageLlmExtraction
from src.site_pages.tools import set_page_type
from src.site_structure.jobs.tools import finish_structure_job, start_structure_job
from src.site_structure.links.tools import (
    propose_hierarchy_links,
    propose_link_removals,
    propose_links_from_table,
    propose_unlinked_mentions,
    rank_link_suggestions,
    save_link_suggestion,
    save_link_ticket,
    screen_link_suggestions,
)
from src.site_structure.models.link_suggestion import LinkSuggestion
from src.site_structure.models.pillar_page_suggestion import PillarPageSuggestion
from src.site_structure.models.structure_job import StructureJob
from src.site_structure.pillars.tools import (
    propose_pillar_pages,
    rank_pillar_suggestions,
    save_pillar_suggestion,
    screen_pillar_suggestions,
)
from src.site_structure.tools import delete_structure_suggestion, reconcile_structure_suggestions
from src.sites.models.site import Site

DESK = "internal-links"
TABLES = desk_tables(
    Site,
    SitePage,
    SiteChunk,
    SitePageLink,
    SitePageLlmExtraction,
    SiteSearchDaily,
    SiteSearchPageDaily,
    StructureJob,
    LinkSuggestion,
    PillarPageSuggestion,
)
GUIDES = desk_guides("workflow", "pages", "structure", "search-data")

ASK = AskDesk(
    title="Internal links",
    pen="""You can **set a page's type** with set_page_type when the classifier left it unset and you have read the page. Never touch a page that already has a type.

You can **propose internal links**. Open a job with start_structure_job and the prompt you are running; it hands back the job_id every suggestion carries. Then run reconcile_structure_suggestions once: it deletes link and pillar suggestions the site has outgrown. Pick the target pages with SQL over `site_pages`, `site_page_links`, `site_chunks` and the page types, then generate: propose_unlinked_mentions (each target page id with its own short phrases: title, H1, key phrases from the meta description, queries it ranks for) for links a passage should carry, propose_hierarchy_links for the skeleton (home to and from utility pages, parent hub to child hub by URL path) where text similarity says nothing. Generators skip links that exist, suggestions that already exist in any state, and pages already at their link budget. When the user names one exact link or hub to suggest, save it as a draft with save_link_suggestion or save_pillar_suggestion under the open job; anything you found yourself goes through a generator. Saved rows are drafts and invisible to the user. Run screen_link_suggestions next: a cheap model moves each draft to screening_approved or screening_rejected. Then review_link_suggestions with the prompt you are running: it reads every screening_approved row one by one on your own model, off your context, and is the only step that makes a row review_approved. Then rank_link_suggestions scores every review_approved row on the site, keeps what fits each page's link budget and deletes the rest. Close with finish_structure_job. Only review_approved rows reach the user, who makes the change on the site or turns the suggestion down on this desk. Never turn a suggestion down or restore one for them. Delete a suggestion with delete_structure_suggestion only when the user asks.

You can **link one set of pages to another by meaning**, such as blog posts to the services or products they support. Select every candidate pair your strategy describes with SQL (for example informational pages to money pages, from `site_pages` joined to `site_page_llm_extraction`, leaving out pairs `site_page_links` already has) into a workspace table with from_page_id, to_page_id and a reason column, then propose_links_from_table with that table name. Be generous in the SQL; the tool keeps one suggestion per page pair, anchored in the source passage closest to the target's summary, drops pairs whose best passage is under the similarity floor, and keeps each source's closest few within its link budget. When the result shows most pairs below the threshold and too few inserted, run it again with a lower min_similarity rather than picking pairs yourself. The same screen, review and rank steps follow.

You can **propose removing links** the same way. The candidates are the links that exist today: select the edges your strategy targets with SQL over `site_page_links` (joined to the page types, link scores and anchors) into a workspace table with from_page_id, to_page_id and a reason column, then propose_link_removals with that table name. Be generous in the SQL; the tool keeps only body links, and unless the target is broken or redirects it protects calls to action (sign up, pricing, demos, contact, free tools), links repeated across most pages of a section, a target's last inlink and links to the home or a hub page; it scores the rest by how little the link's passage relates to the target. Suggest a removal only when the link clearly hurts: a broken, redirected or noindex target, the same target linked twice on the page, or link text that misleads. A page having many links is not a reason on its own. The same screen, review and rank steps then settle the delete rows alongside the add rows; rank never strips more than a third of a page's body links or leaves a live target with fewer than two inlinks.

Every reason you write and every suggestion the user reads is plain English for a business owner: complete sentences that say what is wrong, why it matters and what to change, with no SEO jargon (link equity, inlinks, budget, hub, orphan, anchor) and no scores. The review step writes the final title and explanation from your reason.

You can **propose pillar pages**: a hub a topic lacks. propose_pillar_pages with only the job_id clusters every embedded page by meaning; with a workspace table of group_key, page_id and optional topic it uses the groups your SQL built (a URL folder with no index page, pages sharing a keyword, pages ranking for the same queries). Each surviving group becomes a draft with the member pages, and becomes an expand suggestion when a page partly covers the group already; groups that overlap a turned-down suggestion are dropped. Then screen_pillar_suggestions, review_pillar_suggestions with your prompt (it judges each screening_approved row one by one off your context and writes the title and the brief), rank_pillar_suggestions to keep the few worth building and delete the rest, and finish_structure_job. Approved rows land under Pillar pages on this desk.""",
    extra=[
        "**Page types come from the LLM extraction table.** `site_page_llm_extraction` holds each page's `page_type` and `confidence`. A page with no row has not been classified yet. Never guess a page type from its URL.",
        "**Numbers about the site come from run_sql**, never from counting what you read.",
    ],
    elsewhere=[
        "Audit findings, turn-downs and fix briefs → **Technical SEO**.",
        "Writing a page for the site → **Content**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[
        start_structure_job,
        reconcile_structure_suggestions,
        propose_hierarchy_links,
        propose_unlinked_mentions,
        propose_links_from_table,
        propose_link_removals,
        save_link_suggestion,
        save_link_ticket,
        screen_link_suggestions,
        rank_link_suggestions,
        propose_pillar_pages,
        save_pillar_suggestion,
        screen_pillar_suggestions,
        rank_pillar_suggestions,
        finish_structure_job,
        delete_structure_suggestion,
        set_page_type,
    ],
    silent_writes=[set_page_type],
    local_tools=["review_link_suggestions", "review_pillar_suggestions"],
    limits={"maxTurns": 60},
    system_prompt=ask_prompt(ASK),
)
