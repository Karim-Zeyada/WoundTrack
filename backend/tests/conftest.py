from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytest

# Isolate test storage BEFORE the app is imported.
_TMP = Path(tempfile.mkdtemp(prefix="woundtrack_test_"))
os.environ["WOUNDTRACK_DATA_DIR"] = str(_TMP / "storage")
os.environ["WOUNDTRACK_MODELS_DIR"] = str(_TMP / "models")  # empty -> fallbacks are used
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

SKIN_BGR = (150, 175, 215)
WOUND_BGR = (45, 40, 175)


def make_wound_image(
    wound_radius_px: int = 80,
    marker_side_px: int | None = 100,
    size: tuple[int, int] = (600, 800),
    seed: int = 0,
) -> np.ndarray:
    """Skin-coloured canvas with a red circular 'wound' and an optional ArUco marker."""
    rng = np.random.default_rng(seed)
    h, w = size
    img = np.full((h, w, 3), SKIN_BGR, dtype=np.uint8)
    noise = rng.normal(0, 6, img.shape)
    img = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    cv2.circle(img, (w // 2 + 100, h // 2), wound_radius_px, WOUND_BGR, thickness=-1)

    if marker_side_px:
        from app.cv.calibration import _dictionary

        marker = cv2.aruco.generateImageMarker(_dictionary(), 0, marker_side_px)
        pad = 20
        canvas = cv2.copyMakeBorder(marker, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255)
        y, x = 60, 60
        img[y : y + canvas.shape[0], x : x + canvas.shape[1]] = cv2.cvtColor(
            canvas, cv2.COLOR_GRAY2BGR
        )
    return img


@pytest.fixture
def wound_image() -> np.ndarray:
    return make_wound_image()
