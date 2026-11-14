import hashlib
from collections.abc import Iterable


def plain_text(value: object) -> str:
    return " ".join(("" if value is None else str(value)).lower().split())


def plain_url(value: str) -> str:
    return value.strip().lower().rstrip("/")


def fingerprint(*parts: str, urls: Iterable[str] = ()) -> str:
    key = "\x1f".join([*(plain_text(p) for p in parts), *sorted({plain_url(u) for u in urls})])
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
