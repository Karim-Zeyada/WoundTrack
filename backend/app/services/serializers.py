"""Convert DB rows to API schemas."""

from __future__ import annotations

from app.db import Assessment, Wound
from app.schemas import AssessmentOut, Prediction, Symptoms, Trend, TrendPoint
from app.services.care_tips import care_tips
from app.services.tracking import Measurement, compute_trend


def file_url(relative_path: str | None) -> str | None:
    return f"/files/{relative_path}" if relative_path else None


def assessment_out(a: Assessment) -> AssessmentOut:
    wound_type = (
        Prediction(label=a.wound_type, confidence=a.wound_type_confidence or 0.0)
        if a.wound_type
        else None
    )
    severity = (
        Prediction(label=a.severity, confidence=a.severity_confidence or 0.0)
        if a.severity
        else None
    )
    return AssessmentOut(
        id=a.id or 0,
        wound_id=a.wound_id,
        captured_at=a.captured_at,
        image_url=file_url(a.image_path) or "",
        mask_url=file_url(a.mask_path),
        overlay_url=file_url(a.overlay_path),
        area_px=a.area_px,
        area_cm2=a.area_cm2,
        px_per_cm=a.px_per_cm,
        segmentation_source=a.segmentation_source,
        wound_type=wound_type,
        severity=severity,
        tissue=a.tissue or {},
        redness_delta=a.redness_delta,
        infection_risk=a.infection_risk,  # type: ignore[arg-type]
        infection_reasons=a.infection_reasons or [],
        symptoms=Symptoms(**(a.symptoms or {})),
        quality_flags=a.quality_flags or [],
        care_tips=care_tips(a.wound_type),
    )


def trend_out(wound: Wound, assessments: list[Assessment]) -> Trend:
    result = compute_trend(
        [
            Measurement(
                assessment_id=a.id or 0,
                captured_at=a.captured_at,
                area_cm2=a.area_cm2,
                area_px=a.area_px,
            )
            for a in assessments
        ],
        wound.category,
    )
    return Trend(
        unit=result.unit,  # type: ignore[arg-type]
        points=[
            TrendPoint(assessment_id=i, captured_at=t, area=v, unit=result.unit)  # type: ignore[arg-type]
            for i, t, v in result.points
        ],
        baseline_area=result.baseline_area,
        latest_area=result.latest_area,
        reduction_pct=result.reduction_pct,
        rate_per_week=result.rate_per_week,
        days_elapsed=result.days_elapsed,
        status=result.status,  # type: ignore[arg-type]
        message=result.message,
    )
