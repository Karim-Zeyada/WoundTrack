from __future__ import annotations

import math

import numpy as np
from conftest import make_wound_image

from app.cv.calibration import detect_marker, marker_mask
from app.cv.fallback_segmentation import segment_fallback
from app.cv.quality import check_quality
from app.cv.redness import periwound_redness
from app.cv.tissue import tissue_composition


def test_marker_gives_scale():
    img = make_wound_image(marker_side_px=100)
    cal = detect_marker(img, side_cm=2.0)
    assert cal is not None
    assert abs(cal.px_per_cm - 50.0) < 2.0  # 100 px / 2 cm


def test_no_marker_returns_none():
    assert detect_marker(make_wound_image(marker_side_px=None)) is None


def test_fallback_segmentation_finds_circle_area_within_10_percent():
    img = make_wound_image(wound_radius_px=80)
    cal = detect_marker(img)
    assert cal is not None
    mask = segment_fallback(img, exclude=marker_mask(img.shape[:2], cal))
    expected = math.pi * 80**2
    assert abs((mask > 0).sum() - expected) / expected < 0.10


def test_area_cm2_matches_known_size():
    img = make_wound_image(wound_radius_px=80, marker_side_px=100)  # 50 px/cm
    cal = detect_marker(img)
    mask = segment_fallback(img, exclude=marker_mask(img.shape[:2], cal))
    area_cm2 = (mask > 0).sum() / cal.px_per_cm**2
    true_cm2 = math.pi * (80 / 50) ** 2  # ~8.04 cm²
    assert abs(area_cm2 - true_cm2) / true_cm2 < 0.10


def test_tissue_composition_red_wound_is_granulation():
    img = make_wound_image()
    mask = segment_fallback(img)
    tissue = tissue_composition(img, mask)
    assert tissue["granulation"] > 80
    assert abs(sum(tissue.values()) - 100) < 0.5


def test_tissue_empty_mask_is_zero():
    img = make_wound_image()
    tissue = tissue_composition(img, np.zeros(img.shape[:2], np.uint8))
    assert all(v == 0 for v in tissue.values())


def test_redness_higher_with_red_halo():
    import cv2

    plain = make_wound_image(marker_side_px=None)
    halo = plain.copy()
    cv2.circle(halo, (500, 300), 100, (90, 100, 210), thickness=20)  # reddish ring
    mask = segment_fallback(plain)
    r_plain = periwound_redness(plain, mask)
    r_halo = periwound_redness(halo, mask)
    assert r_plain is not None and r_halo is not None
    assert r_halo > r_plain + 3


def test_quality_flags_dark_and_blurry():
    dark = np.full((200, 200, 3), 10, np.uint8)
    flags = check_quality(dark)
    assert any("dark" in f for f in flags)
    assert any("blurry" in f for f in flags)
    assert check_quality(make_wound_image()) == []
