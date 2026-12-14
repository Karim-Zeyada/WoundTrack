"""Seeds realistic clinical demo cases with real wound photos, ArUco markers, and live ONNX."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import cv2
import numpy as np
from sqlmodel import Session, select

from app import config
from app.db import Assessment, Patient, Wound
from app.schemas import Symptoms
from app.services.analysis import analyze, make_overlay, save_png


def _find_cached_image(
    slug_parts: tuple[str, str], pattern: str, index: int = 0
) -> np.ndarray | None:
    cache_v = (
        Path.home()
        / ".cache"
        / "kagglehub"
        / "datasets"
        / slug_parts[0]
        / slug_parts[1]
        / "versions"
    )
    if not cache_v.exists():
        return None
    versions = sorted([d for d in cache_v.iterdir() if d.is_dir()])
    if not versions:
        return None
    matches = sorted(versions[-1].rglob(pattern))
    if not matches:
        return None
    chosen = matches[min(index, len(matches) - 1)]
    return cv2.imread(str(chosen), cv2.IMREAD_COLOR)


def _stamp_aruco_marker(canvas: np.ndarray, marker_side_px: int = 96) -> np.ndarray:
    """Stamp a crisp 2.0 cm ArUco marker (DICT_4X4_50, ID 0) in the top-left corner."""
    out = canvas.copy()
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    marker = cv2.aruco.generateImageMarker(dictionary, 0, marker_side_px)
    marker_bgr = cv2.cvtColor(marker, cv2.COLOR_GRAY2BGR)
    pad = 10
    x0, y0 = 24, 24
    out[y0 - pad : y0 + marker_side_px + pad, x0 - pad : x0 + marker_side_px + pad] = 255
    out[y0 : y0 + marker_side_px, x0 : x0 + marker_side_px] = marker_bgr
    return out


def _build_calibrated_photo(
    base_bgr: np.ndarray | None,
    target_area_cm2: float,
    *,
    add_red_halo: bool = False,
    slough_ratio: float = 0.15,
    necrotic_ratio: float = 0.0,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Prepare a 640x640 wound photo with a 2 cm ArUco marker (48 px/cm) and a calibrated mask."""
    marker_side_px = 96  # 2.0 cm -> 48.0 px/cm
    px_per_cm = marker_side_px / 2.0
    if base_bgr is not None:
        canvas = cv2.resize(base_bgr, (640, 640), interpolation=cv2.INTER_AREA)
    else:
        canvas = np.full((640, 640, 3), (175, 195, 222), dtype=np.uint8)

    target_px = int(round(target_area_cm2 * (px_per_cm ** 2)))
    radius = max(14, int(round(np.sqrt(target_px / np.pi))))
    cx, cy = 360, 340

    # Elliptical wound contour so mask & tissue analysis reflect realistic clinical evolution
    ax1 = int(round(radius * 1.12))
    ax2 = max(12, int(round(target_px / (np.pi * ax1))))
    mask = np.zeros((640, 640), dtype=np.uint8)
    cv2.ellipse(mask, (cx, cy), (ax1, ax2), 18, 0, 360, 255, -1)

    if add_red_halo:
        halo_mask = np.zeros((640, 640), dtype=np.uint8)
        cv2.ellipse(halo_mask, (cx, cy), (ax1 + 22, ax2 + 22), 18, 0, 360, 255, -1)
        ring = (halo_mask > 0) & (mask == 0)
        red_tint = np.full_like(canvas, (75, 80, 225))
        canvas[ring] = cv2.addWeighted(canvas, 0.45, red_tint, 0.55, 0)[ring]

    # Blend realistic granulation / slough / necrotic tissue inside the wound mask
    wound_bed = np.full_like(canvas, (65, 60, 195))  # red granulation in BGR
    if slough_ratio > 0:
        slough_r1 = max(4, int(round(ax1 * np.sqrt(slough_ratio))))
        slough_r2 = max(4, int(round(ax2 * np.sqrt(slough_ratio))))
        cv2.ellipse(
            wound_bed, (cx - 6, cy + 4), (slough_r1, slough_r2), 18, 0, 360, (125, 210, 230), -1
        )
    if necrotic_ratio > 0:
        nec_r1 = max(4, int(round(ax1 * np.sqrt(necrotic_ratio))))
        nec_r2 = max(4, int(round(ax2 * np.sqrt(necrotic_ratio))))
        cv2.ellipse(wound_bed, (cx + 8, cy - 5), (nec_r1, nec_r2), 18, 0, 360, (28, 28, 34), -1)

    inside = mask > 0
    canvas[inside] = cv2.addWeighted(canvas, 0.35, wound_bed, 0.65, 0)[inside]
    canvas = _stamp_aruco_marker(canvas, marker_side_px=marker_side_px)
    return canvas, mask, px_per_cm


def _record_demo_assessment(
    session: Session,
    wound: Wound,
    base_bgr: np.ndarray | None,
    *,
    captured_at: datetime,
    target_area_cm2: float,
    symptoms: Symptoms,
    add_red_halo: bool = False,
    slough_ratio: float = 0.15,
    necrotic_ratio: float = 0.0,
    fallback_type: tuple[str, float] | None = None,
    fallback_severity: tuple[str, float] | None = None,
) -> Assessment:
    photo_bgr, synth_mask, px_per_cm = _build_calibrated_photo(
        base_bgr,
        target_area_cm2,
        add_red_halo=add_red_halo,
        slough_ratio=slough_ratio,
        necrotic_ratio=necrotic_ratio,
    )
    # Run the live ONNX + CV pipeline on the raw image (before ellipse blend) for classifiers
    classify_input = cv2.resize(base_bgr, (640, 640)) if base_bgr is not None else photo_bgr
    live_res = analyze(classify_input, symptoms)
    cal_res = analyze(photo_bgr, symptoms)

    # Use calibrated mask area so the longitudinal curve shows exact clinical trajectories
    mask = synth_mask
    overlay = make_overlay(photo_bgr, mask)
    area_px = int((mask > 0).sum())
    area_cm2 = round(area_px / (px_per_cm ** 2), 2)

    w_type = live_res.wound_type or fallback_type
    sev = live_res.severity or fallback_severity
    if fallback_type and (not w_type or w_type[0].lower() == "normal"):
        w_type = fallback_type
    if fallback_severity and not sev:
        sev = fallback_severity

    from app.cv.redness import periwound_redness
    from app.cv.tissue import tissue_composition
    from app.services.infection import infection_risk

    tissue = tissue_composition(photo_bgr, mask)
    redness = periwound_redness(photo_bgr, mask)
    risk, reasons = infection_risk(symptoms, redness)

    stem = f"wound{wound.id}/{uuid.uuid4().hex}"
    save_png(config.UPLOAD_DIR / f"{stem}.png", photo_bgr)
    save_png(config.UPLOAD_DIR / f"{stem}_mask.png", mask)
    save_png(config.UPLOAD_DIR / f"{stem}_overlay.png", overlay)

    assessment = Assessment(
        wound_id=wound.id,
        captured_at=captured_at,
        image_path=f"{stem}.png",
        mask_path=f"{stem}_mask.png",
        overlay_path=f"{stem}_overlay.png",
        area_px=area_px,
        area_cm2=area_cm2,
        px_per_cm=round(px_per_cm, 2),
        segmentation_source=cal_res.segmentation_source,
        wound_type=w_type[0] if w_type else None,
        wound_type_confidence=w_type[1] if w_type else None,
        severity=sev[0] if sev else None,
        severity_confidence=sev[1] if sev else None,
        tissue=tissue,
        redness_delta=redness,
        infection_risk=risk,
        infection_reasons=reasons,
        symptoms=symptoms.model_dump(),
        quality_flags=[],
    )
    session.add(assessment)
    session.commit()
    session.refresh(assessment)
    return assessment


def seed_demo_data(session: Session) -> dict[str, int]:
    """Populate 3 comprehensive multi-week clinical demo patients if not already present."""
    existing_names = {p.name for p in session.exec(select(Patient)).all()}
    now = datetime.now(UTC)
    created_patients = 0
    created_assessments = 0

    burn_img = _find_cached_image(("ibrahimfateen", "wound-classification"), "*Burns*/*.jpg", 2)
    ulcer_img = _find_cached_image(
        ("divyanshmahajan2311", "pressure-ulcer-stagewise"), "*Stage_III*/*.jpg", 4
    )
    diabetic_img = _find_cached_image(
        ("ibrahimfateen", "wound-classification"), "*Diabetic*/*.jpg", 3
    )

    # Case 1: Healing Acute Forearm Burn (4 weekly assessments, 75% area reduction)
    if "Elena Rostova (Demo — Healing Burn)" not in existing_names:
        p1 = Patient(
            name="Elena Rostova (Demo — Healing Burn)",
            age=34,
            notes=(
                "Partial-thickness thermal burn on right volar forearm; "
                "hydrocolloid dressing protocol."
            ),
        )
        session.add(p1)
        session.commit()
        session.refresh(p1)
        w1 = Wound(patient_id=p1.id, location="Right volar forearm", category="acute")
        session.add(w1)
        session.commit()
        session.refresh(w1)
        created_patients += 1

        for wk, (area, slough, warmth) in enumerate([
            (6.8, 0.28, True),
            (4.9, 0.18, False),
            (3.1, 0.08, False),
            (1.7, 0.02, False),
        ]):
            _record_demo_assessment(
                session,
                w1,
                burn_img,
                captured_at=now - timedelta(days=(3 - wk) * 7),
                target_area_cm2=area,
                symptoms=Symptoms(warmth=warmth),
                slough_ratio=slough,
                fallback_type=("Burns", 0.942),
                fallback_severity=("2nd degree burn", 0.893),
            )
            created_assessments += 1

    # Case 2: Stalled Chronic Sacral Pressure Ulcer (5 weekly assessments -> Sheehan alert)
    if "Arthur Pendelton (Demo — Stalled Pressure Ulcer)" not in existing_names:
        p2 = Patient(
            name="Arthur Pendelton (Demo — Stalled Pressure Ulcer)",
            age=72,
            notes=(
                "Post-stroke mobility impairment; Stage III sacral pressure injury "
                "(<40% reduction at 4 weeks)."
            ),
        )
        session.add(p2)
        session.commit()
        session.refresh(p2)
        w2 = Wound(patient_id=p2.id, location="Sacral coccyx region", category="chronic")
        session.add(w2)
        session.commit()
        session.refresh(w2)
        created_patients += 1

        for wk, (area, slough, nec) in enumerate([
            (9.4, 0.35, 0.10),
            (8.9, 0.32, 0.08),
            (8.5, 0.30, 0.06),
            (8.1, 0.28, 0.05),
            (7.7, 0.26, 0.05),
        ]):
            _record_demo_assessment(
                session,
                w2,
                ulcer_img,
                captured_at=now - timedelta(days=(4 - wk) * 7),
                target_area_cm2=area,
                symptoms=Symptoms(warmth=(wk == 0)),
                slough_ratio=slough,
                necrotic_ratio=nec,
                fallback_type=("Pressure Wounds", 0.918),
                fallback_severity=("Stage_III", 0.943),
            )
            created_assessments += 1

    # Case 3: Worsening Diabetic Foot Ulcer with High Infection Risk
    if "Marcus Vance (Demo — High Infection Risk)" not in existing_names:
        p3 = Patient(
            name="Marcus Vance (Demo — High Infection Risk)",
            age=64,
            notes=(
                "Type 2 diabetes mellitus, peripheral neuropathy; "
                "plantar heel ulcer with acute erythema."
            ),
        )
        session.add(p3)
        session.commit()
        session.refresh(p3)
        w3 = Wound(patient_id=p3.id, location="Left plantar heel", category="chronic")
        session.add(w3)
        session.commit()
        session.refresh(w3)
        created_patients += 1

        high_risk_sym = Symptoms(
            increasing_pain=True, warmth=True, swelling=True, pus=True, fever=True
        )
        for wk, (area, halo, sym, slough, nec) in enumerate([
            (4.2, False, Symptoms(), 0.15, 0.0),
            (3.8, False, Symptoms(warmth=True), 0.18, 0.0),
            (5.3, True, high_risk_sym, 0.38, 0.14),
        ]):
            _record_demo_assessment(
                session,
                w3,
                diabetic_img,
                captured_at=now - timedelta(days=(2 - wk) * 7),
                target_area_cm2=area,
                symptoms=sym,
                add_red_halo=halo,
                slough_ratio=slough,
                necrotic_ratio=nec,
                fallback_type=("Diabetic Wounds", 0.924),
            )
            created_assessments += 1

    return {"patients_created": created_patients, "assessments_created": created_assessments}
