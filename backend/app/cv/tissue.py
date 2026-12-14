"""Tissue composition by colour (red-yellow-black wound model), measured inside the wound mask.

OpenCV HSV ranges: H 0-180, S 0-255, V 0-255.
- necrotic   : very dark (V < 60)
- slough     : yellow hue (H 15-40) or pale/white low-saturation bright tissue (fibrin)
- granulation: red/pink hue (H < 15 or H > 160)
Anything else is "other" (skin, shadows, dressing remnants).
"""

from __future__ import annotations

import cv2
import numpy as np

TISSUE_CLASSES = ("granulation", "slough", "necrotic", "other")


def tissue_composition(image_bgr: np.ndarray, mask: np.ndarray) -> dict[str, float]:
    inside = mask > 0
    total = int(inside.sum())
    if total == 0:
        return {name: 0.0 for name in TISSUE_CLASSES}

    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    h = hsv[:, :, 0].astype(np.int16)
    s = hsv[:, :, 1].astype(np.int16)
    v = hsv[:, :, 2].astype(np.int16)

    necrotic = v < 60
    slough = ~necrotic & (((h >= 15) & (h <= 40) & (s >= 40)) | ((s < 40) & (v > 170)))
    granulation = ~necrotic & ~slough & ((h < 15) | (h > 160)) & (s >= 40)

    counts = {
        "granulation": int((granulation & inside).sum()),
        "slough": int((slough & inside).sum()),
        "necrotic": int((necrotic & inside).sum()),
    }
    counts["other"] = total - sum(counts.values())
    return {name: round(100.0 * counts[name] / total, 1) for name in TISSUE_CLASSES}
