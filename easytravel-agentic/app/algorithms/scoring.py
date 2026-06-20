"""Deterministic POI scoring and travel pace constraints."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PaceConstraints:
    max_hours: int
    max_spots: int
    min_spots: int
    max_single_transfer: int
    lunch_minutes: int
    buffer_minutes: int


def pace_constraints(profile: dict[str, Any], tags: list[str]) -> PaceConstraints:
    """Map user pace and companion constraints to hard planning limits."""
    pace = profile.get("pace", "moderate")
    if pace == "relaxed":
        constraints = PaceConstraints(7, 4, 2, 45, 90, 10)
    elif pace == "intensive":
        constraints = PaceConstraints(12, 6, 3, 75, 60, 5)
    else:
        constraints = PaceConstraints(10, 5, 3, 60, 75, 8)

    elderly = profile.get("accessibility_needed") or any("老人" in t or "适老" in t for t in tags)
    if not elderly:
        return constraints

    return PaceConstraints(
        max_hours=max(6, constraints.max_hours - 1),
        max_spots=max(2, constraints.max_spots - 1),
        min_spots=max(1, constraints.min_spots - 1),
        max_single_transfer=max(30, constraints.max_single_transfer - 10),
        lunch_minutes=max(90, constraints.lunch_minutes),
        buffer_minutes=max(12, constraints.buffer_minutes),
    )


def score_poi(raw: dict[str, Any], profile: dict[str, Any], tags: list[str], avoid: list[str]) -> float:
    """Score one POI without asking the LLM to make route decisions."""
    text = " ".join(str(raw.get(k, "")) for k in ("name", "category", "evidence", "notes"))
    interest_score = 1.0 if not tags else sum(1 for tag in tags if tag and tag in text) / max(len(tags), 1)
    avoid_hit = any(a and a in text for a in avoid)
    must_visit = bool(raw.get("must_visit")) or any(str(raw.get("name", "")) in t for t in tags)
    popularity = float(raw.get("popularity_score", 0.65))
    freshness = float(raw.get("freshness_score", 0.55 if raw.get("source") == "web_search" else 0.45))
    accessibility = 1.0 if raw.get("elderly_friendly") or profile.get("accessibility_needed") else 0.55
    crowd_penalty = float(raw.get("crowd_penalty", 0.25 if raw.get("crowd_level") == "high" else 0.05))
    booking_risk = float(raw.get("booking_risk", 0.15 if raw.get("ticket_status") == "需预约" else 0.03))

    score = (
        0.30 * interest_score
        + 0.25 * popularity
        + 0.20 * (1.0 if must_visit else 0.0)
        + 0.10 * freshness
        + 0.10 * accessibility
        + 0.05 * float(raw.get("diversity_score", 0.5))
        - 0.15 * crowd_penalty
        - 0.10 * booking_risk
    )
    if avoid_hit:
        score -= 0.7
    return round(max(0.0, score) * 100, 2)
