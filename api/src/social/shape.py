import re
from collections.abc import Iterator
from typing import Any

LINK = re.compile(r"https?://[^\s<>\"')\]]+")
POST_URN = re.compile(r"urn:li:(share|ugcPost):\d+")


def links_in(text: str) -> list[str]:
    return list(dict.fromkeys(m.rstrip(".,;:!?") for m in LINK.findall(text)))


def walk(value: Any) -> Iterator[tuple[str | None, Any]]:
    if isinstance(value, dict):
        for k, v in value.items():
            yield k, v
            yield from walk(v)
    elif isinstance(value, list):
        for v in value:
            yield None, v
            yield from walk(v)


def first_value(value: Any, keys: tuple[str, ...]) -> Any:
    found = {k: v for k, v in walk(value) if k in keys and v not in (None, "")}
    return next((found[k] for k in keys if k in found), None)


def first_match(value: Any, pattern: re.Pattern[str]) -> str | None:
    for _, v in walk(value):
        if isinstance(v, str):
            m = pattern.search(v)
            if m:
                return m.group(0)
    return None


def count(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return int(value)
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None
