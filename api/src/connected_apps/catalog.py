from dataclasses import dataclass, field
from typing import Any, Literal

ACTIVE = "ACTIVE"
INITIATED = "INITIATED"

AuthKind = Literal["managed", "api_key", "oauth"]
ActionKind = Literal["read", "write"]


@dataclass(frozen=True)
class App:
    toolkit: str
    name: str
    auth: AuthKind
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    fixed_arguments: dict[str, dict[str, Any]] = field(default_factory=dict)

    def kind_of(self, action: str) -> ActionKind | None:
        if action in self.reads:
            return "read"
        if action in self.writes:
            return "write"
        return None


@dataclass(frozen=True)
class Desk:
    name: str
    noun: str
    blurb: str
    rule: str
    apps: tuple[App, ...]

    def app(self, toolkit: str) -> App | None:
        return next((a for a in self.apps if a.toolkit == toolkit), None)

    def app_for_action(self, action: str) -> App | None:
        return next((a for a in self.apps if a.kind_of(action) is not None), None)


EMAIL = Desk(
    name="email",
    noun="mailbox",
    blurb="The user's own mailbox (Gmail, Outlook), newsletter tool (Mailchimp, Kit) and sending service (Resend) — connect them, search and read mail, save draft emails and draft newsletters, send an Outlook draft, and send email through Resend once the user approves it.",
    rule="Gmail, Mailchimp and Kit writes save, change or delete drafts. Sending an Outlook draft and Resend send at once: send only email the user approved, exactly as approved; send several approved emails as one batch.",
    apps=(
        App(
            toolkit="gmail",
            name="Gmail",
            auth="managed",
            reads=(
                "GMAIL_FETCH_EMAILS",
                "GMAIL_FETCH_MESSAGE_BY_THREAD_ID",
                "GMAIL_GET_DRAFT",
                "GMAIL_LIST_DRAFTS",
            ),
            writes=("GMAIL_CREATE_EMAIL_DRAFT", "GMAIL_DELETE_DRAFT", "GMAIL_UPDATE_DRAFT"),
        ),
        App(
            toolkit="outlook",
            name="Outlook",
            auth="managed",
            reads=("OUTLOOK_GET_MESSAGE", "OUTLOOK_QUERY_EMAILS"),
            writes=("OUTLOOK_CREATE_DRAFT", "OUTLOOK_CREATE_DRAFT_REPLY", "OUTLOOK_SEND_DRAFT"),
        ),
        App(
            toolkit="mailchimp",
            name="Mailchimp",
            auth="managed",
            reads=(
                "MAILCHIMP_GET_CAMPAIGN_CONTENT",
                "MAILCHIMP_GET_LISTS_INFO",
                "MAILCHIMP_LIST_CAMPAIGNS",
            ),
            writes=("MAILCHIMP_ADD_CAMPAIGN", "MAILCHIMP_SET_CAMPAIGN_CONTENT"),
            fixed_arguments={
                "MAILCHIMP_ADD_CAMPAIGN": {
                    "settings__auto__tweet": False,
                    "settings__auto__fb__post": [],
                }
            },
        ),
        App(
            toolkit="kit",
            name="Kit",
            auth="managed",
            reads=("KIT_GET_BROADCAST", "KIT_LIST_BROADCASTS"),
            writes=("KIT_CREATE_BROADCAST",),
            fixed_arguments={"KIT_CREATE_BROADCAST": {"send_at": None, "public": False}},
        ),
        App(
            toolkit="resend",
            name="Resend",
            auth="api_key",
            reads=("RESEND_LIST_DOMAINS", "RESEND_LIST_EMAILS", "RESEND_RETRIEVE_EMAIL"),
            writes=("RESEND_SEND_BATCH_EMAILS", "RESEND_SEND_EMAIL"),
        ),
    ),
)

CMS = Desk(
    name="cms",
    noun="CMS",
    blurb="The user's own CMS (Webflow, Contentful, WordPress.com) — connect it, read its collections, entries and posts, save pages there as drafts, and publish a Webflow item live when the user asks.",
    rule="Save a page as a draft unless the user asks for it to go live; publish a live Webflow item only with the exact page the user approved.",
    apps=(
        App(
            toolkit="webflow",
            name="Webflow",
            auth="api_key",
            reads=(
                "WEBFLOW_GET_COLLECTION",
                "WEBFLOW_GET_COLLECTION_ITEM",
                "WEBFLOW_LIST_COLLECTIONS",
                "WEBFLOW_LIST_COLLECTION_ITEMS",
                "WEBFLOW_LIST_WEBFLOW_SITES",
            ),
            writes=(
                "WEBFLOW_CREATE_BULK_COLLECTION_ITEMS",
                "WEBFLOW_CREATE_COLLECTION_ITEM",
                "WEBFLOW_CREATE_LIVE_COLLECTION_ITEM",
            ),
            fixed_arguments={"WEBFLOW_CREATE_COLLECTION_ITEM": {"is_draft": True}},
        ),
        App(
            toolkit="contentful",
            name="Contentful",
            auth="managed",
            reads=(
                "CONTENTFUL_GET_CONTENT_TYPES",
                "CONTENTFUL_GET_ENTRY",
                "CONTENTFUL_LIST_ENTRIES",
                "CONTENTFUL_LIST_ENVIRONMENTS",
                "CONTENTFUL_LIST_SPACES",
            ),
            writes=("CONTENTFUL_CREATE_SPACES_ENVIRONMENTS_ENTRIES", "CONTENTFUL_UPDATE_ENTRY"),
        ),
        App(
            toolkit="wordpress_com",
            name="WordPress.com",
            auth="oauth",
            reads=(
                "WORDPRESS_COM_GET_POST",
                "WORDPRESS_COM_LIST_CMS_RESOURCES",
                "WORDPRESS_COM_LIST_CONTENT",
                "WORDPRESS_COM_LIST_SITES",
            ),
            writes=("WORDPRESS_COM_CREATE_DRAFT_POST", "WORDPRESS_COM_UPDATE_DRAFT_POST"),
        ),
    ),
)

CRM = Desk(
    name="crm",
    noun="CRM",
    blurb="The user's own CRM (HubSpot, Attio, Pipedrive) — connect it and add the contacts the user approves.",
    rule="Adds only the contacts the user approved; it cannot read, change or delete records.",
    apps=(
        App(
            toolkit="hubspot",
            name="HubSpot",
            auth="managed",
            reads=(),
            writes=("HUBSPOT_CREATE_CONTACTS",),
        ),
        App(
            toolkit="attio",
            name="Attio",
            auth="managed",
            reads=(),
            writes=("ATTIO_CREATE_PERSON",),
        ),
        App(
            toolkit="pipedrive",
            name="Pipedrive",
            auth="api_key",
            reads=(),
            writes=("PIPEDRIVE_ADD_A_PERSON",),
        ),
    ),
)

DOCS = Desk(
    name="docs",
    noun="docs",
    blurb="The user's own documents (Notion, Google Docs) — connect them, find and read pages, and add new pages, database rows and comments for the user to review.",
    rule="Writes only add new pages, rows or comments; never change or remove what the user wrote.",
    apps=(
        App(
            toolkit="notion",
            name="Notion",
            auth="managed",
            reads=(
                "NOTION_FETCH_COMMENTS",
                "NOTION_GET_PAGE_MARKDOWN",
                "NOTION_QUERY_DATABASE",
                "NOTION_SEARCH_NOTION_PAGE",
            ),
            writes=(
                "NOTION_CREATE_COMMENT",
                "NOTION_CREATE_NOTION_PAGE",
                "NOTION_INSERT_ROW_DATABASE",
            ),
        ),
        App(
            toolkit="googledocs",
            name="Google Docs",
            auth="managed",
            reads=("GOOGLEDOCS_GET_DOCUMENT_PLAINTEXT", "GOOGLEDOCS_SEARCH_DOCUMENTS"),
            writes=("GOOGLEDOCS_CREATE_DOCUMENT", "GOOGLEDOCS_CREATE_DOCUMENT_MARKDOWN"),
        ),
    ),
)

COMMUNITY = Desk(
    name="community",
    noun="community",
    blurb="Communities the user takes part in (Reddit) — connect the account, read a thread, and publish a post or reply the user wrote or approved.",
    rule="Posts publicly under the user's name: a new post or a reply only where the user picked, with the exact text they approved. Edit only the user's own Reddit post or comment, when they ask.",
    apps=(
        App(
            toolkit="reddit",
            name="Reddit",
            auth="managed",
            reads=(
                "REDDIT_EXPAND_MORE_COMMENTS",
                "REDDIT_GET_SUBREDDIT_RULES",
                "REDDIT_RETRIEVE_POST_COMMENTS",
            ),
            writes=(
                "REDDIT_CREATE_REDDIT_POST",
                "REDDIT_EDIT_REDDIT_COMMENT_OR_POST",
                "REDDIT_POST_REDDIT_COMMENT",
            ),
        ),
    ),
)

ISSUES = Desk(
    name="issues",
    noun="issue tracker",
    blurb="The user's own issue tracker (GitHub Issues, Linear, Jira) — connect it, list the repositories, teams and projects, search and read existing issues, and create the issues, comments and issue links the user approves.",
    rule="Creates an issue, a comment or a link between issues only in the repository or project the user picked, with the exact text they approved. Never close or edit an existing issue.",
    apps=(
        App(
            toolkit="github",
            name="GitHub",
            auth="managed",
            reads=(
                "GITHUB_GET_AN_ISSUE",
                "GITHUB_LIST_ISSUE_COMMENTS",
                "GITHUB_LIST_REPOSITORIES_FOR_THE_AUTHENTICATED_USER",
                "GITHUB_LIST_REPOSITORY_ISSUES",
                "GITHUB_SEARCH_ISSUES_AND_PULL_REQUESTS",
            ),
            writes=("GITHUB_CREATE_AN_ISSUE", "GITHUB_CREATE_AN_ISSUE_COMMENT"),
        ),
        App(
            toolkit="linear",
            name="Linear",
            auth="managed",
            reads=(
                "LINEAR_GET_LINEAR_ISSUE",
                "LINEAR_LIST_LINEAR_PROJECTS",
                "LINEAR_LIST_LINEAR_TEAMS",
                "LINEAR_SEARCH_ISSUES",
            ),
            writes=("LINEAR_CREATE_LINEAR_ISSUE", "LINEAR_CREATE_LINEAR_ISSUE_RELATION"),
        ),
        App(
            toolkit="jira",
            name="Jira",
            auth="managed",
            reads=("JIRA_GET_ALL_PROJECTS", "JIRA_GET_ISSUE_TYPES", "JIRA_SEARCH_ISSUES"),
            writes=("JIRA_CREATE_ISSUE", "JIRA_CREATE_ISSUE_LINK"),
        ),
    ),
)

DESKS: dict[str, Desk] = {d.name: d for d in (EMAIL, CMS, CRM, DOCS, COMMUNITY, ISSUES)}

SEARCH_CONSOLE = "google_search_console"
ANALYTICS = "google_analytics"

SOURCES = Desk(
    name="sources",
    noun="data source",
    blurb="The website's own Google Search Console and Google Analytics, synced into Meelu every day.",
    rule="Read only. Meelu pulls the data on a schedule; no agent tool reaches these accounts.",
    apps=(
        App(
            toolkit=SEARCH_CONSOLE,
            name="Google Search Console",
            auth="managed",
            reads=(),
            writes=(),
        ),
        App(toolkit=ANALYTICS, name="Google Analytics", auth="managed", reads=(), writes=()),
    ),
)

TWITTER = "twitter"
LINKEDIN = "linkedin"
TWITTER_CREATE_POST = "TWITTER_CREATION_OF_A_POST"
TWITTER_LOOKUP_POST = "TWITTER_POST_LOOKUP_BY_POST_ID"
TWITTER_ME = "TWITTER_USER_LOOKUP_ME"
LINKEDIN_CREATE_POST = "LINKEDIN_CREATE_LINKED_IN_POST"
LINKEDIN_ME = "LINKEDIN_GET_MY_INFO"
LINKEDIN_REACTIONS = "LINKEDIN_LIST_REACTIONS"

SOCIAL = Desk(
    name="social",
    noun="social account",
    blurb="The user's own X (Twitter) and LinkedIn accounts — publish the text posts the user approved and track each post's engagement.",
    rule="Publishes publicly under the user's name, only the exact text the user approved, and records the post for tracking.",
    apps=(
        App(
            toolkit=TWITTER,
            name="X (Twitter)",
            auth="managed",
            reads=(TWITTER_ME, TWITTER_LOOKUP_POST),
            writes=(TWITTER_CREATE_POST,),
        ),
        App(
            toolkit=LINKEDIN,
            name="LinkedIn",
            auth="managed",
            reads=(LINKEDIN_ME, LINKEDIN_REACTIONS),
            writes=(LINKEDIN_CREATE_POST,),
            fixed_arguments={LINKEDIN_CREATE_POST: {"lifecycleState": "PUBLISHED"}},
        ),
    ),
)

BUSINESS_PROFILE = "google_business_profile"
GBP_ACCOUNTS = "GOOGLE_BUSINESS_PROFILE_GET_ACCOUNTS"
GBP_LOCATIONS = "GOOGLE_BUSINESS_PROFILE_LIST_LOCATIONS"
GBP_LOCATION = "GOOGLE_BUSINESS_PROFILE_GET_LOCATION"
GBP_REVIEWS = "GOOGLE_BUSINESS_PROFILE_GET_REVIEWS"
GBP_DAILY_METRICS = "GOOGLE_BUSINESS_PROFILE_GET_DAILY_METRICS"
GBP_SEARCH_KEYWORDS = "GOOGLE_BUSINESS_PROFILE_LIST_SEARCH_KEYWORD_IMPRESSIONS"
GBP_CATEGORIES = "GOOGLE_BUSINESS_PROFILE_GET_CATEGORIES"
GBP_UPDATE_LOCATION = "GOOGLE_BUSINESS_PROFILE_UPDATE_LOCATION"
GBP_REPLY = "GOOGLE_BUSINESS_PROFILE_UPDATE_REVIEW_REPLY"
GBP_DELETE_REPLY = "GOOGLE_BUSINESS_PROFILE_DELETE_REVIEW_REPLY"
GBP_CREATE_POST = "GOOGLE_BUSINESS_PROFILE_CREATE_LOCAL_POST"
GBP_DELETE_POST = "GOOGLE_BUSINESS_PROFILE_DELETE_LOCAL_POST"

LOCAL_SEO = Desk(
    name="local-seo",
    noun="business profile",
    blurb="The user's own Google Business Profile — read and update the profile, read reviews and reply to them, and publish profile posts the user approved.",
    rule="Changes the public profile only with the exact change the user approved; replies to a review and publishes a post only with the exact text the user approved.",
    apps=(
        App(
            toolkit=BUSINESS_PROFILE,
            name="Google Business Profile",
            auth="managed",
            reads=(
                GBP_ACCOUNTS,
                GBP_LOCATIONS,
                GBP_LOCATION,
                GBP_REVIEWS,
                GBP_DAILY_METRICS,
                GBP_SEARCH_KEYWORDS,
                GBP_CATEGORIES,
            ),
            writes=(
                GBP_UPDATE_LOCATION,
                GBP_REPLY,
                GBP_DELETE_REPLY,
                GBP_CREATE_POST,
                GBP_DELETE_POST,
            ),
        ),
    ),
)

LISTED: tuple[Desk, ...] = (*DESKS.values(), SOCIAL, LOCAL_SEO)

CONNECTABLE: dict[str, Desk] = {
    **DESKS,
    SOCIAL.name: SOCIAL,
    LOCAL_SEO.name: LOCAL_SEO,
    SOURCES.name: SOURCES,
}
