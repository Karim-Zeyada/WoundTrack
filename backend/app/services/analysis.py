"""End-to-end analysis of one wound photo."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from app.cv.calibration import detect_marker, marker_mask
from app.cv.fallback_segmentation import largest_component, segment_fallback
from app.cv.quality import check_quality
from app.cv.redness import periwound_redness
from app.cv.tissue import tissue_composition
from app.ml import registry
from app.schemas import Symptoms
from app.services.care_tips import normalize_type
from app.services.infection import infection_risk

MAX_SIDE_PX = 1600  # downscale huge phone photos for speed


@dataclass
class AnalysisResult:
    mask: np.ndarray
    overlay: np.ndarray
    area_px: int
    area_cm2: float | None
    px_per_cm: float | None
    segmentation_source: str
    wound_type: tuple[str, float] | None
    severity: tuple[str, float] | None
    tissue: dict[str, float]
    redness_delta: float | None
    infection_risk: str
    infection_reasons: list[str]
    quality_flags: list[str] = field(default_factory=list)


def decode_image(data: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("file is not a readable image")
    h, w = image.shape[:2]
    scale = MAX_SIDE_PX / max(h, w)
    if scale < 1:
        image = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return image


def _severity_model_for(wound_type: str | None) -> str | None:
    key = normalize_type(wound_type)
    return {"burn": "burn_degree", "pressure": "ulcer_stage"}.get(key or "")


def make_overlay(image_bgr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    overlay = image_bgr.copy()
    tint = np.zeros_like(image_bgr)
    tint[:, :] = (160, 200, 40)  # teal-ish in BGR
    inside = mask > 0
    overlay[inside] = cv2.addWeighted(image_bgr, 0.6, tint, 0.4, 0)[inside]
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, contours, -1, (120, 160, 20), 2)
    return overlay


def analyze(image_bgr: np.ndarray, symptoms: Symptoms) -> AnalysisResult:
    flags = check_quality(image_bgr)

    calibration = detect_marker(image_bgr)
    exclude = marker_mask(image_bgr.shape[:2], calibration) if calibration else None
    if calibration is None:
        flags.append("no calibration marker found: area shown in pixels only")

    # 1) wound type, then severity for burns / pressure ulcers (two-stage)
    wound_type = registry.classify("wound_type", image_bgr)
    is_normal_skin = bool(
        wound_type
        and normalize_type(wound_type[0]) == "normal"
        and wound_type[1] >= 0.70
    )
    severity = None
    if not is_normal_skin:
        severity_model = _severity_model_for(wound_type[0] if wound_type else None)
        if severity_model:
            severity = registry.classify(severity_model, image_bgr)

    # 2) segmentation (deep model if available, otherwise classical baseline)
    mask = registry.segment(image_bgr)
    source = "model"
    if is_normal_skin:
        if mask is None:
            mask = np.zeros(image_bgr.shape[:2], dtype=np.uint8)
            source = "fallback"
        else:
            if exclude is not None:
                mask[exclude > 0] = 0
            mask = largest_component(mask)
            total_pixels = image_bgr.shape[0] * image_bgr.shape[1]
            if total_pixels > 0 and (mask > 0).sum() / total_pixels < 0.001:
                mask = np.zeros(image_bgr.shape[:2], dtype=np.uint8)
        if not (mask > 0).any():
            flags.append("normal skin detected: no active wound identified")
    elif mask is None:
        mask = segment_fallback(image_bgr, exclude=exclude)
        source = "fallback"
    else:
        if exclude is not None:
            mask[exclude > 0] = 0
        mask = largest_component(mask)

    area_px = int((mask > 0).sum())
    if area_px == 0 and not is_normal_skin:
        flags.append("no wound region detected")
    area_cm2 = (
        round(area_px / calibration.px_per_cm**2, 2) if calibration and area_px > 0 else None
    )

    # 3) tissue colour + periwound redness -> infection risk
    tissue = tissue_composition(image_bgr, mask)
    redness = periwound_redness(image_bgr, mask, exclude=exclude)
    risk, reasons = infection_risk(symptoms, redness)

    return AnalysisResult(
        mask=mask,
        overlay=make_overlay(image_bgr, mask),
        area_px=area_px,
        area_cm2=area_cm2,
        px_per_cm=round(calibration.px_per_cm, 2) if calibration else None,
        segmentation_source=source,
        wound_type=wound_type,
        severity=severity,
        tissue=tissue,
        redness_delta=redness,
        infection_risk=risk,
        infection_reasons=reasons,
        quality_flags=flags,
    )


def save_png(path: Path, image: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError(f"could not encode {path.name}")
    path.write_bytes(buf.tobytes())
