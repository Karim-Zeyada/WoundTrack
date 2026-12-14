"""Periwound redness (erythema) score.

Compares mean Lab a* (redness) in a thin ring around the wound with a reference ring of
skin farther away. A positive delta means the skin next to the wound is redder than normal skin,
which is one sign of inflammation/infection.
"""

from __future__ import annotations

import cv2
import numpy as np


def _dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    return cv2.dilate(mask, kernel)


def periwound_redness(
    image_bgr: np.ndarray,
    mask: np.ndarray,
    exclude: np.ndarray | None = None,
    ring_px: int | None = None,
) -> float | None:
    if not (mask > 0).any():
        return None

    if ring_px is None:
        # scale ring with wound size: ~10% of the equivalent diameter, at least 8 px
        diameter = 2.0 * np.sqrt((mask > 0).sum() / np.pi)
        ring_px = max(8, int(0.1 * diameter))

    near = _dilate(mask, ring_px)
    far_inner = _dilate(mask, 2 * ring_px)
    far_outer = _dilate(mask, 3 * ring_px)

    periwound = (near > 0) & ~(mask > 0)
    reference = (far_outer > 0) & ~(far_inner > 0)
    if exclude is not None:
        periwound &= ~(exclude > 0)
        reference &= ~(exclude > 0)
    if periwound.sum() < 20 or reference.sum() < 20:
        return None

    a_channel = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)[:, :, 1].astype(np.float32)
    return round(float(a_channel[periwound].mean() - a_channel[reference].mean()), 2)
