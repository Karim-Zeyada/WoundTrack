from __future__ import annotations

import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from pydantic import ValidationError
from sqlmodel import Session, func, select

from app import config
from app.cv.calibration import detect_marker
from app.cv.quality import check_quality
from app.db import Assessment, Patient, Wound, get_session
from app.schemas import AssessmentOut, PrecheckOut, Symptoms, WoundDetail, WoundOut
from app.services.analysis import analyze, decode_image, save_png
from app.services.report import build_report
from app.services.serializers import assessment_out, trend_out

router = APIRouter(prefix="/api", tags=["wounds"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def wound_out(session: Session, wound: Wound) -> WoundOut:
    count = session.exec(
        select(func.count()).select_from(Assessment).where(Assessment.wound_id == wound.id)
    ).one()
    return WoundOut(**wound.model_dump(), assessment_count=count)


def _get_wound(session: Session, wound_id: int) -> Wound:
    wound = session.get(Wound, wound_id)
    if wound is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "wound not found")
    return wound


def _assessments(session: Session, wound_id: int) -> list[Assessment]:
    return list(
        session.exec(
            select(Assessment)
            .where(Assessment.wound_id == wound_id)
            .order_by(Assessment.captured_at)
        ).all()
    )


@router.post("/precheck", response_model=PrecheckOut)
async def precheck_photo(image: UploadFile = File(...)) -> PrecheckOut:
    """Fast quality and ArUco marker pre-check right after snapping a photo on the phone."""
    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "upload a JPEG, PNG or WebP")
    data = await image.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "image larger than 15 MB")
    try:
        bgr = decode_image(data)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    flags = check_quality(bgr)
    cal = detect_marker(bgr)
    return PrecheckOut(
        marker_detected=cal is not None,
        px_per_cm=round(cal.px_per_cm, 2) if cal else None,
        quality_flags=flags,
        ok=len(flags) == 0,
    )


@router.get("/wounds/{wound_id}", response_model=WoundDetail)
def get_wound(wound_id: int, session: Session = Depends(get_session)) -> WoundDetail:
    wound = _get_wound(session, wound_id)
    patient = session.get(Patient, wound.patient_id)
    assessments = _assessments(session, wound_id)
    return WoundDetail(
        **wound_out(session, wound).model_dump(),
        patient_name=patient.name if patient else "",
        assessments=[assessment_out(a) for a in assessments],
        trend=trend_out(wound, assessments),
    )


@router.post(
    "/wounds/{wound_id}/assessments",
    response_model=AssessmentOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_assessment(
    wound_id: int,
    image: UploadFile = File(...),
    symptoms: str = Form("{}"),
    captured_at: datetime | None = Form(None),
    session: Session = Depends(get_session),
) -> AssessmentOut:
    _get_wound(session, wound_id)

    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "upload a JPEG, PNG or WebP")
    data = await image.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "image larger than 15 MB")

    try:
        parsed_symptoms = Symptoms(**json.loads(symptoms or "{}"))
    except (json.JSONDecodeError, ValidationError, TypeError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid symptoms") from exc

    try:
        bgr = decode_image(data)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    result = analyze(bgr, parsed_symptoms)

    stem = f"wound{wound_id}/{uuid.uuid4().hex}"
    save_png(config.UPLOAD_DIR / f"{stem}.png", bgr)
    save_png(config.UPLOAD_DIR / f"{stem}_mask.png", result.mask)
    save_png(config.UPLOAD_DIR / f"{stem}_overlay.png", result.overlay)

    assessment = Assessment(
        wound_id=wound_id,
        image_path=f"{stem}.png",
        mask_path=f"{stem}_mask.png",
        overlay_path=f"{stem}_overlay.png",
        area_px=result.area_px,
        area_cm2=result.area_cm2,
        px_per_cm=result.px_per_cm,
        segmentation_source=result.segmentation_source,
        wound_type=result.wound_type[0] if result.wound_type else None,
        wound_type_confidence=result.wound_type[1] if result.wound_type else None,
        severity=result.severity[0] if result.severity else None,
        severity_confidence=result.severity[1] if result.severity else None,
        tissue=result.tissue,
        redness_delta=result.redness_delta,
        infection_risk=result.infection_risk,
        infection_reasons=result.infection_reasons,
        symptoms=parsed_symptoms.model_dump(),
        quality_flags=result.quality_flags,
    )
    if captured_at is not None:
        from datetime import UTC

        assessment.captured_at = (
            captured_at if captured_at.tzinfo is not None else captured_at.replace(tzinfo=UTC)
        )
    session.add(assessment)
    session.commit()
    session.refresh(assessment)
    return assessment_out(assessment)


@router.get("/assessments/{assessment_id}", response_model=AssessmentOut)
def get_assessment(assessment_id: int, session: Session = Depends(get_session)) -> AssessmentOut:
    assessment = session.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "assessment not found")
    return assessment_out(assessment)


@router.delete("/assessments/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assessment(assessment_id: int, session: Session = Depends(get_session)) -> Response:
    assessment = session.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "assessment not found")
    session.delete(assessment)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/wounds/{wound_id}/report.pdf")
def wound_report(wound_id: int, session: Session = Depends(get_session)) -> Response:
    wound = _get_wound(session, wound_id)
    patient = session.get(Patient, wound.patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "patient not found")
    assessments = _assessments(session, wound_id)
    pdf = build_report(patient, wound, assessments, trend_out(wound, assessments))
    filename = f"woundtrack_wound{wound_id}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
