from src.agent_scope.ask import AskDesk, ask_prompt
from src.agent_scope.lib import AgentScope, desk_guides, desk_tables
from src.local_seo.models import (
    LocalLocation,
    LocalMetricsDaily,
    LocalPost,
    LocalProfileChange,
    LocalReview,
    LocalSearchTermsMonthly,
    LocalSuggestion,
)
from src.local_seo.tools import (
    add_business_location,
    delete_local_suggestion,
    publish_business_post,
    reply_to_review,
    save_local_suggestion,
    save_review_reply_drafts,
    update_business_profile,
    update_local_suggestion,
)
from src.profile.models.profile import Profile
from src.site_pages.models.site_page import SitePage
from src.sites.models.site import Site
from src.social.models.social_linkedin_post import SocialLinkedinPost
from src.social.models.social_twitter_post import SocialTwitterPost

DESK = "local-seo"
TABLES = desk_tables(
    Site,
    Profile,
    LocalLocation,
    LocalReview,
    LocalMetricsDaily,
    LocalSearchTermsMonthly,
    LocalPost,
    LocalProfileChange,
    LocalSuggestion,
    SitePage,
    SocialTwitterPost,
    SocialLinkedinPost,
)
GUIDES = desk_guides("workflow", "local-seo")

ASK = AskDesk(
    title="Local SEO",
    pen="""This desk works on the user's own Google Business Profile.

**Setup.** When no location is in local_locations, list the Google locations the connected account manages and add the one the user picks with add_business_location. When no Google account is connected, say the user connects Google Business Profile on the Local SEO screen.

**Changes to Google wait for the user.** update_business_profile changes the public profile, reply_to_review posts a public reply, and publish_business_post publishes a profile update. Draft first, show the exact change, and call the write only after the user says yes, with exactly what they approved. save_review_reply_drafts only saves drafts in Meelu for the user to post from the desk.

**Findings become suggestions.** When you find something missing, inconsistent or worth adding, save it with save_local_suggestion: its kind, what to do and why in plain words, the evidence, and two or three key numbers as facts. Read local_suggestions first; when the save says one already exists in any state, do not save it again; update_local_suggestion changes one, delete_local_suggestion only when the user asks.

You can also **write a note for later tasks** with save_note when the user states a standing rule, such as how replies should sound.""",
    extra=[
        "**Sync before you judge.** Sync the location when the question depends on the latest profile, reviews or numbers, or when synced_at is more than a few hours old.",
        "**The SEO desk is always loaded here.** Use its keyword research, search suggestions and Search Console data to ground suggested services, categories and description wording in real searches.",
        "**Meelu suggests, the owner decides.** Never change the website, and never change the profile beyond what the user approved.",
    ],
    elsewhere=[
        "Writing a service page for the site → **Content**.",
        "Crawl and markup problems on the site → **Technical SEO**.",
        "Posting on X or LinkedIn → **Social**.",
        "Deeper statistics over the performance numbers → **Analytics**.",
    ],
)

scope = AgentScope(
    desk=DESK,
    tables=TABLES,
    guides=GUIDES,
    writes=[
        add_business_location,
        update_business_profile,
        save_review_reply_drafts,
        reply_to_review,
        publish_business_post,
        save_local_suggestion,
        update_local_suggestion,
        delete_local_suggestion,
    ],
    silent_writes=[save_review_reply_drafts],
    providers=["seo-data"],
    loaded_desks=("seo",),
    limits={"maxTurns": 60},
    system_prompt=ask_prompt(ASK),
)
