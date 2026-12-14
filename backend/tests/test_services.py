from __future__ import annotations

from datetime import datetime, timedelta

from app.schemas import Symptoms
from app.services.care_tips import care_tips, normalize_type
from app.services.infection import infection_risk
from app.services.tracking import Measurement, compute_trend

T0 = datetime(2026, 12, 1, 10, 0)


def series(areas: list[float], every_days: int = 7, cm2: bool = True) -> list[Measurement]:
    return [
        Measurement(
            assessment_id=i + 1,
            captured_at=T0 + timedelta(days=i * every_days),
            area_cm2=a if cm2 else None,
            area_px=int(a * 100),
        )
        for i, a in enumerate(areas)
    ]


def test_single_point_is_insufficient():
    assert compute_trend(series([5.0]), "chronic").status == "insufficient_data"


def test_healing_chronic_wound():
    r = compute_trend(series([10, 8, 6.5, 5.5, 5.0]), "chronic")  # 50% in 4 weeks
    assert r.status == "healing"
    assert r.reduction_pct == 50.0
    assert r.unit == "cm2"
    assert r.rate_per_week == 1.25


def test_stalled_chronic_wound_after_4_weeks():
    r = compute_trend(series([10, 9.5, 9, 8.5, 8]), "chronic")  # 20% in 4 weeks
    assert r.status == "stalled"


def test_slow_acute_wound_is_not_stalled():
    r = compute_trend(series([10, 9.5, 9, 8.5, 8]), "acute")
    assert r.status == "healing"


def test_worsening_beats_other_rules():
    r = compute_trend(series([10, 8, 9.5]), "chronic")
    assert r.status == "worsening"


def test_pixel_fallback_when_any_cm2_missing():
    m = series([10, 8])
    m[1] = Measurement(2, m[1].captured_at, None, 800)
    assert compute_trend(m, "acute").unit == "px"


def test_infection_risk_levels():
    assert infection_risk(Symptoms(), None) == ("low", [])
    level, reasons = infection_risk(Symptoms(pus=True), 7.0)
    assert level == "medium" and len(reasons) == 2
    level, _ = infection_risk(Symptoms(pus=True, fever=True), 13.0)
    assert level == "high"


def test_care_tips_mapping():
    assert normalize_type("Pressure Wounds") == "pressure"
    assert normalize_type("Burns") == "burn"
    assert normalize_type(None) is None
    assert len(care_tips("Diabetic Wounds")) > 1
    assert len(care_tips(None)) == 1  # only red flags
