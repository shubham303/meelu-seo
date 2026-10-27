from typing import Literal

SUGGESTION_ID_PREFIX = "sgs"

SuggestionState = Literal["open", "approved", "rejected", "done"]

SuggestionPriority = Literal["p0", "p1", "p2", "p3"]

MAX_URLS = 50

SUGGESTION_NOT_FOUND = "No such SEO suggestion on this website."

REPORT_NOT_FOUND = "No such report on this website."

NOTHING_TO_UPDATE = (
    "Nothing to change. Send title, suggestion, evidence, urls, keyword, priority, state, "
    "rejectionReason or reportId."
)

REASON_ONLY_WHEN_REJECTED = "A rejection reason only goes with the rejected state."
