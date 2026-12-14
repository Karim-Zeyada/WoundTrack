"""API request/response contracts (keep in sync with frontend/src/api/types.ts)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

WoundCategory = Literal["acute", "chronic"]
RiskLevel = Literal["low", "medium", "high"]


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    age: int | None = Field(default=None, ge=0, le=130)
    notes: str | None = Field(default=None, max_length=1000)


class PatientOut(BaseModel):
    id: int
    name: str
    age: int | None
    notes: str | None
    created_at: datetime
    wound_count: int = 0


class WoundCreate(BaseModel):
    location: str = Field(min_length=1, max_length=120)
    category: WoundCategory = "acute"


class WoundOut(BaseModel):
    id: int
    patient_id: int
    location: str
    category: WoundCategory
    created_at: datetime
    assessment_count: int = 0


class Symptoms(BaseModel):
    increasing_pain: bool = False
    warmth: bool = False
    swelling: bool = False
    pus: bool = False
    bad_odor: bool = False
    fever: bool = False


class Prediction(BaseModel):
    label: str
    confidence: float


class AssessmentOut(BaseModel):
    id: int
    wound_id: int
    captured_at: datetime
    image_url: str
    mask_url: str | None
    overlay_url: str | None
    area_px: int
    area_cm2: float | None
    px_per_cm: float | None
    segmentation_source: str
    wound_type: Prediction | None
    severity: Prediction | None
    tissue: dict[str, float]
    redness_delta: float | None
    infection_risk: RiskLevel
    infection_reasons: list[str]
    symptoms: Symptoms
    quality_flags: list[str]
    care_tips: list[str]


class TrendPoint(BaseModel):
    assessment_id: int
    captured_at: datetime
    area: float
    unit: Literal["cm2", "px"]


class Trend(BaseModel):
    unit: Literal["cm2", "px"] | None
    points: list[TrendPoint]
    baseline_area: float | None
    latest_area: float | None
    reduction_pct: float | None
    rate_per_week: float | None
    days_elapsed: float | None
    status: Literal["insufficient_data", "healing", "stalled", "worsening"]
    message: str


class WoundDetail(WoundOut):
    patient_name: str
    assessments: list[AssessmentOut]
    trend: Trend


class ModelStatus(BaseModel):
    name: str
    loaded: bool
    file: str
    labels: list[str]
    metric_summary: str | None = None


class PrecheckOut(BaseModel):
    marker_detected: bool
    px_per_cm: float | None
    quality_flags: list[str]
    ok: bool

