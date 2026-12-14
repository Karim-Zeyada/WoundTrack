from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlmodel import Session

from app.cv.calibration import generate_marker_png
from app.db import get_session
from app.ml import registry
from app.schemas import ModelStatus
from app.services.demo_seed import seed_demo_data

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/models", response_model=list[ModelStatus])
def models() -> list[ModelStatus]:
    out = []
    for name in registry.MODEL_NAMES:
        m = registry.get_model(name)
        out.append(
            ModelStatus(
                name=name,
                loaded=m.loaded,
                file=m.path.name,
                labels=m.labels,
                metric_summary=m.metric_summary if m.loaded else None,
            )
        )
    return out


@router.post("/models/reload", response_model=list[ModelStatus])
def reload() -> list[ModelStatus]:
    registry.reload_models()
    return models()


@router.post("/demo/seed")
def seed_demo(session: Session = Depends(get_session)) -> dict[str, int]:
    """Seed 3 multi-week clinical demo cases (Burn, Pressure Ulcer, Diabetic Ulcer)."""
    return seed_demo_data(session)


@router.get("/marker.png")
def marker() -> Response:
    """Printable ArUco calibration marker. Print so the black square is exactly 2 cm wide."""
    return Response(content=generate_marker_png(), media_type="image/png")
