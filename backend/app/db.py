"""SQLite persistence with SQLModel."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, Session, SQLModel, create_engine

from app import config


def utcnow() -> datetime:
    return datetime.now(UTC)


class Patient(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    age: int | None = None
    notes: str | None = None
    created_at: datetime = Field(default_factory=utcnow)


class Wound(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patient.id", index=True)
    location: str  # e.g. "left heel"
    category: str = "acute"  # "acute" | "chronic"
    created_at: datetime = Field(default_factory=utcnow)


class Assessment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    wound_id: int = Field(foreign_key="wound.id", index=True)
    captured_at: datetime = Field(default_factory=utcnow, index=True)

    image_path: str
    mask_path: str | None = None
    overlay_path: str | None = None

    area_px: int = 0
    area_cm2: float | None = None
    px_per_cm: float | None = None
    segmentation_source: str = "fallback"  # "model" | "fallback"

    wound_type: str | None = None
    wound_type_confidence: float | None = None
    severity: str | None = None
    severity_confidence: float | None = None

    tissue: dict[str, float] = Field(default_factory=dict, sa_column=Column(JSON))
    redness_delta: float | None = None
    infection_risk: str = "low"
    infection_reasons: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    symptoms: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    quality_flags: list[str] = Field(default_factory=list, sa_column=Column(JSON))


_engine = None


def get_engine():
    global _engine
    if _engine is None:
        config.ensure_dirs()
        _engine = create_engine(
            f"sqlite:///{config.DB_PATH}", connect_args={"check_same_thread": False}
        )
    return _engine


def init_db() -> None:
    SQLModel.metadata.create_all(get_engine())


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session
