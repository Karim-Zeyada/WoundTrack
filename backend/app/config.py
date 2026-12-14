"""Central configuration. Override paths with environment variables (used by tests)."""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = Path(os.environ.get("WOUNDTRACK_DATA_DIR", BACKEND_DIR / "storage"))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "woundtrack.db"
MODELS_DIR = Path(os.environ.get("WOUNDTRACK_MODELS_DIR", BACKEND_DIR / "models"))

# Printed calibration marker (see GET /api/marker.png)
MARKER_DICT = "DICT_4X4_50"
MARKER_ID = 0
MARKER_SIDE_CM = float(os.environ.get("WOUNDTRACK_MARKER_SIDE_CM", "2.0"))

# Image quality thresholds
BLUR_MIN_VARIANCE = 60.0
BRIGHTNESS_MIN = 50.0
BRIGHTNESS_MAX = 220.0

# Healing rules
CHRONIC_REVIEW_DAYS = 28  # 4 weeks
CHRONIC_MIN_REDUCTION_PCT = 40.0  # Sheehan et al., Diabetes Care 2003
WORSENING_INCREASE_PCT = 10.0

CORS_ORIGINS = os.environ.get(
    "WOUNDTRACK_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")


def ensure_dirs() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
