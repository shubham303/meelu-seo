from typing import Literal

SUGGESTION_ID_PREFIX = "sgs"

SuggestionState = Literal["open", "approved", "rejected", "done"]

SuggestionPriority = Literal["p0", "p1", "p2", "p3"]

SuggestionKind = Literal[
    "new_page", "content_plan", "improve_page", "fix_split", "internal_link", "title", "other"
]

MAX_URLS = 50

MAX_FACTS = 4

SUGGESTION_NOT_FOUND = "No such SEO suggestion on this website."

DUPLICATE_SUGGESTION = (
    "This suggestion already exists (id {id}, state {state}): same kind, keyword or title "
    "and pages. It was not saved again."
)

NOTHING_TO_UPDATE = (
    "Nothing to change. Send kind, title, suggestion, evidence, facts, urls, keyword, "
    "priority, state or rejectionReason."
)

REASON_ONLY_WHEN_REJECTED = "A rejection reason only goes with the rejected state."
