from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.lib import AgentScope, desk_guides, desk_tables
from src.backlinks.models.site_backlink import SiteBacklink
from src.backlinks.models.site_backlink_prospect import SiteBacklinkProspect
from src.backlinks.tools import (
    add_backlink_prospect,
    dismiss_backlink_opportunities,
    fetch_backlinks,
    remove_backlink_domain,
)
from src.seo.site_seo.models.site_competitor import SiteCompetitor
from src.site_pages.models.site_page import SitePage
from src.site_pages.models.site_page_llm_extraction import SitePageLlmExtraction
from src.sites.models.site import Site

DESK = "backlinks"
TABLES = desk_tables(
    Site, SiteBacklink, SiteBacklinkProspect, SiteCompetitor, SitePage, SitePageLlmExtraction
)
GUIDES = desk_guides("workflow", "backlinks")

ASK = AskDesk(
    title="Backlinks",
    produces="an answer about who links to this website and its competitors, why, and which page deserves the link",
    pen="""You can **fetch backlinks** with fetch_backlinks for saved competitors only: read `site_competitors` first, fetch just the ones the user names from it, and say how many before you start, since each domain spends vendor credit. A domain that is not saved is saved on the SEO desk first; never fetch one you guessed.

When a competitor is no longer in `site_competitors` but its backlinks are still in `site_backlinks`, its links keep showing as opportunities. Offer to clear them with remove_backlink_domain.

You can **add a site to the opportunities** with add_backlink_prospect when the user agrees, such as an unlinked mention or a site they name: give the page the link would go on and a one-line reason. List the sites with their reasons first and add the ones the user approves.

You can **dismiss opportunities** with dismiss_backlink_opportunities and **remove a domain's backlinks** with remove_backlink_domain, only when the user agrees. When you suggest a clean-up, list each domain with its reason first and act on the ones the user approves.

You do not find people to contact and you do not write outreach. You say who links, why they link, and which page on this website deserves the same link.""",
    extra=[
        "**Read the linking page before you judge.** Read the example linking page when the reason it links a competitor is not plain from the stored anchor and page title.",
        "**Match to a real page.** A page you recommend must exist in `site_pages`; search them with search_page. Never invent a URL.",
        "**Unlinked mentions come from the web.** Search the web for the site's name and domain, and leave out pages that already link it.",
    ],
    elsewhere=[
        "Saving or removing competitors → **SEO**.",
        "Writing a page that could earn links → **Content**.",
        "Counts, trends and groupings over the backlink table → **Analytics**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[
        fetch_backlinks,
        add_backlink_prospect,
        dismiss_backlink_opportunities,
        remove_backlink_domain,
    ],
    limits={"maxTurns": 40},
    system_prompt=ask_prompt(ASK),
)
