"""Healing trend analytics and alerts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app import config


@dataclass(frozen=True)
class Measurement:
    assessment_id: int
    captured_at: datetime
    area_cm2: float | None
    area_px: int


@dataclass(frozen=True)
class TrendResult:
    unit: str | None
    points: list[tuple[int, datetime, float]]
    baseline_area: float | None
    latest_area: float | None
    reduction_pct: float | None
    rate_per_week: float | None
    days_elapsed: float | None
    status: str
    message: str


def compute_trend(measurements: list[Measurement], category: str) -> TrendResult:
    """Healing trend of one wound.

    Uses cm² when every measurement has it, otherwise falls back to pixel area (only meaningful
    if photos were taken from a similar distance). Rules:
    - worsening: latest area > previous area by more than WORSENING_INCREASE_PCT
    - stalled (chronic only): >= 4 weeks since baseline and < 40% reduction
    """
    ordered = sorted(measurements, key=lambda m: m.captured_at)
    use_cm2 = bool(ordered) and all(m.area_cm2 is not None for m in ordered)
    unit = "cm2" if use_cm2 else ("px" if ordered else None)
    points = [
        (m.assessment_id, m.captured_at, float(m.area_cm2 if use_cm2 else m.area_px))
        for m in ordered
    ]

    if len(points) < 2:
        return TrendResult(
            unit=unit,
            points=points,
            baseline_area=points[0][2] if points else None,
            latest_area=points[-1][2] if points else None,
            reduction_pct=None,
            rate_per_week=None,
            days_elapsed=None,
            status="insufficient_data",
            message="Add at least two photos of this wound to see a healing trend.",
        )

    baseline, latest, previous = points[0][2], points[-1][2], points[-2][2]
    days = (points[-1][1] - points[0][1]).total_seconds() / 86400.0
    reduction = 100.0 * (baseline - latest) / baseline if baseline > 0 else 0.0
    rate = (baseline - latest) / (days / 7.0) if days > 0 else None

    increase_vs_previous = 100.0 * (latest - previous) / previous if previous > 0 else 0.0
    if increase_vs_previous > config.WORSENING_INCREASE_PCT:
        status = "worsening"
        message = (
            f"The wound grew {increase_vs_previous:.0f}% since the last photo. "
            "Please contact a doctor or nurse."
        )
    elif (
        category == "chronic"
        and days >= config.CHRONIC_REVIEW_DAYS
        and reduction < config.CHRONIC_MIN_REDUCTION_PCT
    ):
        status = "stalled"
        message = (
            f"Only {reduction:.0f}% smaller after {days:.0f} days (expected at least "
            f"{config.CHRONIC_MIN_REDUCTION_PCT:.0f}% by 4 weeks). Ask your clinician to review "
            "the treatment plan."
        )
    else:
        status = "healing"
        message = f"The wound is {reduction:.0f}% smaller than the first photo."

    return TrendResult(
        unit=unit,
        points=points,
        baseline_area=round(baseline, 2),
        latest_area=round(latest, 2),
        reduction_pct=round(reduction, 1),
        rate_per_week=round(rate, 3) if rate is not None else None,
        days_elapsed=round(days, 1),
        status=status,
        message=message,
    )
