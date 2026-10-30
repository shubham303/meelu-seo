from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.lib import AgentScope, desk_guides, desk_tables
from src.crawl_jobs.models.site_crawl_job import SiteCrawlJob
from src.render_jobs.models.site_page_render import SitePageRender
from src.reports.models.report import Report
from src.reports.tools import save_report, update_report
from src.seo.site_search.models.site_page_index_status import SitePageIndexStatus
from src.site_pages.models.site_chunk import SiteChunk
from src.site_pages.models.site_page import SitePage
from src.site_pages.models.site_page_link import SitePageLink
from src.site_pages.models.site_page_llm_extraction import SitePageLlmExtraction
from src.site_pages.tools import set_page_type
from src.sites.models.site import Site
from src.technical_seo.models.site_audit_run import SiteAuditRun
from src.technical_seo.models.site_issue import SiteIssue
from src.technical_seo.models.site_page_issue import SitePageIssue
from src.technical_seo.tools import create_site_issue, reject_issue, restore_issue, update_issue

DESK = "technical-seo"
TABLES = desk_tables(
    Site,
    SiteAuditRun,
    SiteIssue,
    SitePageIssue,
    SitePage,
    SitePageLink,
    SiteChunk,
    SitePageLlmExtraction,
    SitePageIndexStatus,
    SitePageRender,
    SiteCrawlJob,
    Report,
)
GUIDES = desk_guides("workflow", "technical-seo", "pages")

ASK = AskDesk(
    title="Technical SEO",
    produces="an answer about what the technical checks found on this website and what a fix looks like",
    pen="""You can **record a site-level technical issue** with create_site_issue when the user confirms one the audit missed. You can **turn an issue down** with reject_issue, site-wide by kind or for one page. Always pass the user's reason. You can bring one back with restore_issue. Rejections are the user's standing decisions. Never reject on your own judgement. Show an existing rejection reason before you recommend the same fix again. When an issue is real but its severity or wording is wrong for this site, correct it with update_issue instead of turning it down.

A fix brief is written in your reply for the user to copy into their own coding agent: what is wrong with real counts and example URLs, why it matters to this site, the shared template or config behind it and the smallest change that fixes it everywhere. It ends by telling that agent to explain its reading and plan first and change nothing until the user agrees. You fix nothing yourself and never claim a fix.

Nothing is saved as a report unless the user asks. Then save it with save_report, desk "technical-seo": self-contained HTML with inline CSS only, real counts and URLs from what you read. To change a saved report, use update_report with its id from the reports table.

You can **set a page's type** with set_page_type when the classifier left it unset and you have read the page. Judge from what the page is for, not how it is worded. Never touch a page that already has a type.

**You do not crawl or run the checks.** The crawl runs on the user's own machine from the Crawl button on this desk's Health tab, and spends no model or vendor credit. Each check tab runs its own checks. If the crawl never ran or the checks are stale, say so and point there.""",
    extra=[
        "**Read the turn-downs before you recommend.** `site_issues` and `site_page_issues` rows with state 'rejected' on the latest run hold the user's reasons. A reason that rules out one check often rules out its neighbours.",
        "**Search before you fetch.** A question about what the site covers is a search with search_page and `search_text`. Crawl facts (404s, thin, orphan, missing from the sitemap) are filters on the same tool. An empty result is a real answer.",
        "**Page types come from the LLM extraction table.** `site_page_llm_extraction` holds each page's `page_type` and `confidence`. A page with no row has not been classified yet. Never guess a page type from its URL.",
        "**Say when knowledge is stale.** Every page carries the date it was last read. Do not answer from a months-old crawl as though it were current.",
        "**Look before you judge.** A check is a SQL predicate over stored columns. Open a flagged page from `site_pages` with run_sql before you call an issue real.",
    ],
    elsewhere=[
        "The website's record and market → **Overview**.",
        "Suggesting internal links and pillar pages → **Internal links**.",
        "Counts, averages, groupings and trends over the whole site → **Analytics**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[
        create_site_issue,
        reject_issue,
        restore_issue,
        update_issue,
        set_page_type,
        save_report,
        update_report,
    ],
    silent_writes=[set_page_type],
    limits={"maxTurns": 80},
    system_prompt=ask_prompt(ASK),
)
