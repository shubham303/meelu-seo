from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from src.local_seo.models.location import LocalLocation
from src.local_seo.models.profile_change import LocalProfileChange
from src.local_seo.models.review import LocalReview
from src.local_seo.schemas import REVIEW_STALE_DAYS, SPECIAL_HOURS_AHEAD_DAYS
from src.providers.seo_data.shape import own_domain


@dataclass(frozen=True)
class Finding:
    kind: str
    severity: str
    detail: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CheckInput:
    location: LocalLocation
    site_domain: str
    reviews: list[LocalReview] | None
    unseen_google_changes: list[LocalProfileChange] | None
    today: date


def website(i: CheckInput) -> Finding | None:
    uri = i.location.website_uri
    if not uri:
        return Finding("website_missing", "high", "The profile has no website.")
    host = own_domain(uri)
    site = own_domain(i.site_domain)
    if site and host != site and not host.endswith("." + site):
        return Finding(
            "website_other_domain",
            "high",
            f"The profile links to {host}, not {site}.",
            {"websiteUri": uri},
        )
    return None


def phone(i: CheckInput) -> Finding | None:
    if not i.location.phone:
        return Finding("phone_missing", "high", "The profile has no phone number.")
    return None


def primary_category(i: CheckInput) -> Finding | None:
    if not i.location.primary_category:
        return Finding("primary_category_missing", "high", "The profile has no primary category.")
    return None


def additional_categories(i: CheckInput) -> Finding | None:
    if not i.location.additional_categories:
        return Finding(
            "additional_categories_missing",
            "medium",
            "The profile has no additional categories.",
            {"primaryCategory": i.location.primary_category},
        )
    return None


def services(i: CheckInput) -> Finding | None:
    if not i.location.services:
        return Finding("services_missing", "high", "The services section is empty.")
    return None


def description(i: CheckInput) -> Finding | None:
    if not (i.location.description or "").strip():
        return Finding("description_missing", "medium", "The profile has no description.")
    return None


def regular_hours(i: CheckInput) -> Finding | None:
    if not i.location.hours:
        return Finding("hours_missing", "high", "The profile has no opening hours.")
    return None


def special_date(entry: Any) -> date | None:
    if not isinstance(entry, dict):
        return None
    raw = entry.get("startDate") or entry.get("date")
    if isinstance(raw, dict):
        try:
            return date(int(raw["year"]), int(raw["month"]), int(raw["day"]))
        except (KeyError, TypeError, ValueError):
            return None
    if isinstance(raw, str):
        try:
            return date.fromisoformat(raw[:10])
        except ValueError:
            return None
    return None


def special_hours(i: CheckInput) -> Finding | None:
    horizon = i.today + timedelta(days=SPECIAL_HOURS_AHEAD_DAYS)
    upcoming = [
        d
        for d in map(special_date, i.location.special_hours or [])
        if d and i.today <= d <= horizon
    ]
    if not upcoming:
        return Finding(
            "special_hours_missing",
            "low",
            f"No special hours are set for the next {SPECIAL_HOURS_AHEAD_DAYS} days.",
        )
    return None


def profile_status(i: CheckInput) -> Finding | None:
    state = i.location.profile_state or {}
    problems = [
        label
        for key, label in (
            ("suspended", "suspended"),
            ("duplicate", "flagged as a duplicate"),
            ("disabled", "disabled"),
        )
        if state.get(key)
    ]
    if state.get("verified") is False:
        problems.insert(0, "not verified")
    if problems:
        return Finding(
            "profile_status",
            "high",
            "The profile is " + ", ".join(problems) + ".",
            {"profileState": state},
        )
    return None


def scan_center(i: CheckInput) -> Finding | None:
    loc = i.location
    has_profile_point = loc.lat is not None and loc.lng is not None
    has_center = loc.scan_center_lat is not None and loc.scan_center_lng is not None
    if not has_profile_point and not has_center:
        return Finding(
            "scan_center_missing",
            "high",
            "Map scans need a centre point. The profile hides the address, so enter one.",
        )
    return None


def unanswered_reviews(i: CheckInput) -> Finding | None:
    if i.reviews is None:
        return None
    waiting = [r for r in i.reviews if not r.reply]
    if not waiting:
        return None
    negative = [r for r in waiting if (r.rating or 5) <= 2]
    return Finding(
        "unanswered_reviews",
        "high" if negative else "medium",
        f"{len(waiting)} review{'s' if len(waiting) != 1 else ''} without a reply"
        + (f", {len(negative)} with 1 or 2 stars." if negative else "."),
        {
            "unanswered": len(waiting),
            "negative": len(negative),
            "reviewIds": [r.id for r in (negative or waiting)[:5]],
        },
    )


def review_recency(i: CheckInput) -> Finding | None:
    if i.reviews is None:
        return None
    dates = [r.posted_at for r in i.reviews if r.posted_at]
    latest = max(dates, default=None)
    cutoff = datetime.now(UTC) - timedelta(days=REVIEW_STALE_DAYS)
    if latest is None or latest < cutoff:
        return Finding(
            "reviews_stale",
            "medium",
            f"No new review in the last {REVIEW_STALE_DAYS} days.",
            {"lastReviewAt": latest.isoformat() if latest else None},
        )
    return None


def google_edits(i: CheckInput) -> Finding | None:
    if not i.unseen_google_changes:
        return None
    fields = sorted({c.field for c in i.unseen_google_changes})
    return Finding(
        "google_edits",
        "high",
        f"Google changed {', '.join(fields)} on the profile.",
        {"changeIds": [c.id for c in i.unseen_google_changes], "fields": fields},
    )


PROFILE_CHECKS = (
    website,
    phone,
    primary_category,
    additional_categories,
    services,
    description,
    regular_hours,
    special_hours,
    profile_status,
    scan_center,
)
REVIEW_CHECKS = (unanswered_reviews, review_recency)
CHANGE_CHECKS = (google_edits,)

KINDS_BY_CHECK = {
    website: ("website_missing", "website_other_domain"),
    phone: ("phone_missing",),
    primary_category: ("primary_category_missing",),
    additional_categories: ("additional_categories_missing",),
    services: ("services_missing",),
    description: ("description_missing",),
    regular_hours: ("hours_missing",),
    special_hours: ("special_hours_missing",),
    profile_status: ("profile_status",),
    scan_center: ("scan_center_missing",),
    unanswered_reviews: ("unanswered_reviews",),
    review_recency: ("reviews_stale",),
    google_edits: ("google_edits",),
}


def run_checks(i: CheckInput) -> tuple[list[Finding], set[str]]:
    checks = list(PROFILE_CHECKS)
    if i.reviews is not None:
        checks.extend(REVIEW_CHECKS)
    if i.unseen_google_changes is not None:
        checks.extend(CHANGE_CHECKS)
    findings = [f for f in (c(i) for c in checks) if f is not None]
    covered = {k for c in checks for k in KINDS_BY_CHECK[c]}
    return findings, covered
