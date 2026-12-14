from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, func, select

from app.db import Patient, Wound, get_session
from app.schemas import PatientCreate, PatientOut, WoundCreate, WoundOut

router = APIRouter(prefix="/api/patients", tags=["patients"])


def _patient_out(session: Session, patient: Patient) -> PatientOut:
    count = session.exec(
        select(func.count()).select_from(Wound).where(Wound.patient_id == patient.id)
    ).one()
    return PatientOut(**patient.model_dump(), wound_count=count)


@router.get("", response_model=list[PatientOut])
def list_patients(session: Session = Depends(get_session)) -> list[PatientOut]:
    patients = session.exec(select(Patient).order_by(Patient.created_at.desc())).all()
    return [_patient_out(session, p) for p in patients]


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(body: PatientCreate, session: Session = Depends(get_session)) -> PatientOut:
    patient = Patient(**body.model_dump())
    session.add(patient)
    session.commit()
    session.refresh(patient)
    return _patient_out(session, patient)


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, session: Session = Depends(get_session)) -> PatientOut:
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "patient not found")
    return _patient_out(session, patient)


@router.get("/{patient_id}/wounds", response_model=list[WoundOut])
def list_wounds(patient_id: int, session: Session = Depends(get_session)) -> list[WoundOut]:
    if session.get(Patient, patient_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "patient not found")
    from app.routers.wounds import wound_out  # local import avoids a cycle

    wounds = session.exec(
        select(Wound).where(Wound.patient_id == patient_id).order_by(Wound.created_at.desc())
    ).all()
    return [wound_out(session, w) for w in wounds]


@router.post(
    "/{patient_id}/wounds", response_model=WoundOut, status_code=status.HTTP_201_CREATED
)
def create_wound(
    patient_id: int, body: WoundCreate, session: Session = Depends(get_session)
) -> WoundOut:
    if session.get(Patient, patient_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "patient not found")
    from app.routers.wounds import wound_out

    wound = Wound(patient_id=patient_id, **body.model_dump())
    session.add(wound)
    session.commit()
    session.refresh(wound)
    return wound_out(session, wound)
