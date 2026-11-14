import re
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from typing import Any

STARS = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5}
CURSOR_KEYS = ("nextPageToken", "next_page_token", "next_cursor", "nextCursor", "cursor")


def snake(key: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def pick(value: Any, key: str) -> Any:
    if not isinstance(value, dict):
        return None
    if key in value:
        return value[key]
    return value.get(snake(key))


def walk(value: Any) -> Iterator[Any]:
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk(v)


def dicts(value: Any, test: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    return [d for d in walk(value) if isinstance(d, dict) and test(d)]


def items(value: Any, key: str) -> list[dict[str, Any]]:
    for d in walk(value):
        found = pick(d, key)
        if isinstance(found, list):
            return [i for i in found if isinstance(i, dict)]
    return []


def cursor(value: Any) -> str | None:
    if not isinstance(value, dict):
        return None
    for d in walk(value):
        for key in CURSOR_KEYS:
            found = d.get(key) if isinstance(d, dict) else None
            if isinstance(found, str) and found:
                return found
    return None


def number(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int | float):
        return int(value)
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    return None


def decimal(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def day(value: Any) -> date | None:
    if isinstance(value, dict):
        y, m, d = (
            number(pick(value, "year")),
            number(pick(value, "month")),
            number(pick(value, "day")),
        )
        if y and m and d:
            return date(y, m, d)
        return None
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def stars(value: Any) -> int | None:
    if isinstance(value, str) and value.upper() in STARS:
        return STARS[value.upper()]
    return number(value)
