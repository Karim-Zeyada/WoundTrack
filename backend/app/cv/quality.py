"""Photo quality checks: blur and exposure."""

from __future__ import annotations

import cv2
import numpy as np

from app import config


def check_quality(image_bgr: np.ndarray) -> list[str]:
    """Return a list of human-readable quality problems (empty list = OK)."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    flags: list[str] = []

    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if blur_var < config.BLUR_MIN_VARIANCE:
        flags.append("blurry: hold the phone still and tap to focus")

    brightness = float(gray.mean())
    if brightness < config.BRIGHTNESS_MIN:
        flags.append("too dark: use more light (no flash)")
    elif brightness > config.BRIGHTNESS_MAX:
        flags.append("overexposed: avoid direct light or flash")

    return flags
