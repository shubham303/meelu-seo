import re
from typing import Any

from src.technical_seo.constants import (
    CUSTOM_ISSUE_KIND,
    SITE_ISSUE_SEVERITIES,
    SITE_ISSUE_STATES,
    SITE_ISSUE_TYPES,
)

MAX_ISSUE_CHARS = 2_000

MAX_REASON_CHARS = 2_000

MAX_TRIGGER_CHARS = 40

MAX_KIND_CHARS = 60

KIND_WORDS = 6


def blank(value: Any) -> bool:
    return value is None or value == ""


def state(value: Any) -> str:
    chosen = str(value)
    if chosen not in SITE_ISSUE_STATES:
        raise ValueError(
            f'Invalid state "{chosen}". Allowed values: {", ".join(SITE_ISSUE_STATES)}.'
        )
    return chosen


def severity(value: Any) -> str:
    chosen = str(value)
    if chosen not in SITE_ISSUE_SEVERITIES:
        raise ValueError(
            f'Invalid severity "{chosen}". Allowed values: {", ".join(SITE_ISSUE_SEVERITIES)}.'
        )
    return chosen


def issue_type(value: Any) -> str:
    chosen = str(value)
    if chosen not in SITE_ISSUE_TYPES:
        raise ValueError(f'Invalid type "{chosen}". Allowed values: {", ".join(SITE_ISSUE_TYPES)}.')
    return chosen


def kind_slug(value: Any) -> str:
    text = str(value if value is not None else "").strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:MAX_KIND_CHARS].strip("-")


def kind(value: Any) -> str:
    return kind_slug(value) or CUSTOM_ISSUE_KIND


def kind_from_issue(issue: Any) -> str:
    words = str(issue if issue is not None else "").split()[:KIND_WORDS]
    return kind_slug(" ".join(words)) or CUSTOM_ISSUE_KIND


def kinds(value: Any) -> list[str] | None:
    if value is None:
        return None
    parts: list[str] = []
    for part in value if isinstance(value, list) else [value]:
        parts.extend(str(part).split(","))
    chosen = [kind_slug(p) for p in parts if kind_slug(p)]
    return chosen or None


def issue_text(value: Any) -> str:
    text = str(value if value is not None else "").strip()
    if not text:
        raise ValueError("An issue needs a wording.")
    return text[:MAX_ISSUE_CHARS]


def reason(value: Any) -> str | None:
    text = str(value if value is not None else "").strip()
    return text[:MAX_REASON_CHARS] if text else None


def trigger(value: Any) -> str:
    text = str(value if value is not None else "user").strip()
    return text[:MAX_TRIGGER_CHARS] if text else "user"


def matched_pages(value: Any) -> int:
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        return 1
    return n or 1
