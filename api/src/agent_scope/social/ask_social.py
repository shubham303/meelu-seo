from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.lib import AgentScope, desk_guides, desk_tables
from src.seo.site_traffic.models.site_traffic_channels_daily import SiteTrafficChannelsDaily
from src.seo.site_traffic.models.site_traffic_landing_daily import SiteTrafficLandingDaily
from src.seo.site_traffic.models.site_traffic_sync import SiteTrafficSync
from src.seo.site_traffic.models.site_traffic_totals_daily import SiteTrafficTotalsDaily
from src.sites.models.site import Site
from src.social.models.social_linkedin_post import SocialLinkedinPost
from src.social.models.social_twitter_post import SocialTwitterPost
from src.social.tools import publish_social_post

DESK = "social"
TABLES = desk_tables(
    Site,
    SocialTwitterPost,
    SocialLinkedinPost,
    SiteTrafficTotalsDaily,
    SiteTrafficChannelsDaily,
    SiteTrafficLandingDaily,
    SiteTrafficSync,
)
GUIDES = desk_guides("workflow", "social")

ASK = AskDesk(
    title="Social",
    pen="""You can **publish a text post** on the user's own X or LinkedIn account with publish_social_post, only with the exact text the user approved and on the platform they picked. Draft it first, show it, and publish only after the user says yes. No images or video. Every post published this way is recorded for tracking; posts made outside Meelu are not tracked.

When no account is connected, say the user connects X or LinkedIn on the Social screen.""",
    extra=[
        "**Fresh numbers first.** Before judging engagement, refresh the recorded posts' numbers on the platforms the question covers.",
        "**A post's effect is a before-and-after on Analytics.** Compare the platform's sessions in the days after a post with the days before it, and say when posts sit too close together to tell apart.",
        "**Correlation, not proof.** Say how many posts a pattern rests on, and call it too thin when it rests on a handful.",
    ],
    elsewhere=[
        "Writing a page for the site → **Content**.",
        "Deeper statistics over traffic, such as change points or period comparison → **Analytics**.",
        "Search Console and keyword questions → **SEO**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[publish_social_post],
    limits={"maxTurns": 40},
    system_prompt=ask_prompt(ASK),
)
