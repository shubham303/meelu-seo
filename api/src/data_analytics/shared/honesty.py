from __future__ import annotations

from collections.abc import Iterable
from enum import Enum

from pydantic import BaseModel, Field


class TrustLevel(str, Enum):
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    NONE = "none"
    UNASSESSED = "unassessed"


_ORDER = {
    TrustLevel.NONE: 0,
    TrustLevel.UNASSESSED: 1,
    TrustLevel.LOW: 2,
    TrustLevel.MODERATE: 3,
    TrustLevel.HIGH: 4,
}


class Trust(BaseModel):
    """How much to trust a result, and why."""

    level: TrustLevel = TrustLevel.UNASSESSED
    caveats: list[str] = Field(default_factory=list)
    basis: list[str] = Field(default_factory=list)
    declined: bool = False
    decline_reason: str | None = None


def _dedupe(items: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(items))


def unassessed() -> Trust:
    return Trust(
        level=TrustLevel.UNASSESSED,
        caveats=["Confidence not yet assessed for this method — interpret with care."],
    )


def decline(
    reason: str,
    *,
    caveats: Iterable[str] | None = None,
    basis: Iterable[str] | None = None,
) -> Trust:
    return Trust(
        level=TrustLevel.NONE,
        declined=True,
        decline_reason=reason,
        caveats=list(caveats or []),
        basis=list(basis or []),
    )


def from_sample_size(
    n: int, *, low: int = 30, moderate: int = 100, label: str = "observations"
) -> Trust:
    if n < low:
        return Trust(
            level=TrustLevel.LOW,
            caveats=[f"Small sample ({n} {label}) — estimates are noisy; treat as directional."],
            basis=[f"n={n}"],
        )
    if n < moderate:
        return Trust(
            level=TrustLevel.MODERATE,
            caveats=[f"Moderate sample ({n} {label}) — reasonable but not definitive."],
            basis=[f"n={n}"],
        )
    return Trust(level=TrustLevel.HIGH, basis=[f"n={n}"])


def combine(*trusts: Trust) -> Trust:
    present = [t for t in trusts if t is not None]
    if not present:
        return unassessed()
    declined = [t for t in present if t.declined]
    caveats = _dedupe(c for t in present for c in t.caveats)
    basis = _dedupe(b for t in present for b in t.basis)
    if declined:
        return Trust(
            level=TrustLevel.NONE,
            declined=True,
            decline_reason=declined[0].decline_reason,
            caveats=caveats,
            basis=basis,
        )
    level = min((TrustLevel(t.level) for t in present), key=lambda lv: _ORDER[lv])
    return Trust(level=level, caveats=caveats, basis=basis)


def with_caveats(trust: Trust, *caveats: str) -> Trust:
    return trust.model_copy(update={"caveats": _dedupe([*trust.caveats, *caveats])})
