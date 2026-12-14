"""Classical wound segmentation used until the M4 ONNX model is trained.

Wounds are usually redder than the surrounding skin, so we threshold the Lab a* (red-green)
channel with Otsu and keep the largest connected component. Crude, but enough for development
and as a baseline to compare the deep model against in the report.
"""

from __future__ import annotations

import cv2
import numpy as np


def segment_fallback(image_bgr: np.ndarray, exclude: np.ndarray | None = None) -> np.ndarray:
    """Return a uint8 mask (0/255) of the most likely wound region."""
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    a_channel = cv2.GaussianBlur(lab[:, :, 1], (7, 7), 0)
    _, mask = cv2.threshold(a_channel, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    if exclude is not None:
        mask[exclude > 0] = 0

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return largest_component(mask)


def largest_component(mask: np.ndarray) -> np.ndarray:
    count, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    if count <= 1:
        return np.zeros_like(mask)
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    out = np.zeros_like(mask)
    out[labels == largest] = 255
    # fill holes so slough/necrosis islands inside the wound are counted
    contours, _ = cv2.findContours(out, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, contours, -1, 255, thickness=cv2.FILLED)
    return out
