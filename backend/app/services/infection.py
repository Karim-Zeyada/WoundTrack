"""Infection-risk level from periwound redness + patient-reported symptoms."""

from __future__ import annotations

from app.schemas import Symptoms

REDNESS_MODERATE = 6.0  # Lab a* units above reference skin
REDNESS_HIGH = 12.0

SYMPTOM_WEIGHTS: dict[str, tuple[int, str]] = {
    "increasing_pain": (1, "pain is increasing"),
    "warmth": (1, "the area feels warm"),
    "swelling": (1, "swelling around the wound"),
    "bad_odor": (1, "bad smell from the wound"),
    "pus": (2, "pus or cloudy discharge"),
    "fever": (2, "fever"),
}


def infection_risk(symptoms: Symptoms, redness_delta: float | None) -> tuple[str, list[str]]:
    score = 0
    reasons: list[str] = []

    if redness_delta is not None:
        if redness_delta >= REDNESS_HIGH:
            score += 2
            reasons.append("strong redness around the wound")
        elif redness_delta >= REDNESS_MODERATE:
            score += 1
            reasons.append("mild redness around the wound")

    for key, (weight, text) in SYMPTOM_WEIGHTS.items():
        if getattr(symptoms, key):
            score += weight
            reasons.append(text)

    level = "high" if score >= 4 else "medium" if score >= 2 else "low"
    return level, reasons
