"""Scale calibration with a printed ArUco marker of known side length."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from app import config


@dataclass(frozen=True)
class Calibration:
    px_per_cm: float
    corners: np.ndarray  # (4, 2) float32 marker corners in image coordinates


def _dictionary():
    return cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, config.MARKER_DICT))


def generate_marker_png(side_px: int = 400, border_px: int = 40) -> bytes:
    """Printable marker. Print it so the black square measures MARKER_SIDE_CM."""
    marker = cv2.aruco.generateImageMarker(_dictionary(), config.MARKER_ID, side_px)
    canvas = cv2.copyMakeBorder(
        marker, border_px, border_px, border_px, border_px, cv2.BORDER_CONSTANT, value=255
    )
    ok, buf = cv2.imencode(".png", canvas)
    if not ok:
        raise RuntimeError("could not encode marker")
    return buf.tobytes()


def detect_marker(image_bgr: np.ndarray, side_cm: float | None = None) -> Calibration | None:
    side_cm = side_cm or config.MARKER_SIDE_CM
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    detector = cv2.aruco.ArucoDetector(_dictionary(), cv2.aruco.DetectorParameters())
    corners, ids, _ = detector.detectMarkers(gray)
    if ids is None:
        return None

    for marker_corners, marker_id in zip(corners, ids.flatten(), strict=True):
        if int(marker_id) != config.MARKER_ID:
            continue
        pts = marker_corners.reshape(4, 2).astype(np.float32)
        sides = [float(np.linalg.norm(pts[i] - pts[(i + 1) % 4])) for i in range(4)]
        return Calibration(px_per_cm=float(np.mean(sides)) / side_cm, corners=pts)
    return None


def marker_mask(shape: tuple[int, int], calibration: Calibration, pad_px: int = 12) -> np.ndarray:
    """Binary mask (uint8 0/255) covering the marker plus padding, to exclude it from analysis."""
    mask = np.zeros(shape, dtype=np.uint8)
    cv2.fillConvexPoly(mask, calibration.corners.astype(np.int32), 255)
    if pad_px > 0:
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * pad_px + 1, 2 * pad_px + 1))
        mask = cv2.dilate(mask, kernel)
    return mask
