"""Tests exercising the real trained ONNX models in backend/models/ when available."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from conftest import make_wound_image

from app import config
from app.ml import registry
from app.schemas import Symptoms
from app.services.analysis import analyze

REAL_MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


@pytest.fixture
def live_models():
    onnx_files = [REAL_MODELS_DIR / f"{name}.onnx" for name in registry.MODEL_NAMES]
    if not all(p.exists() for p in onnx_files):
        pytest.skip("trained ONNX models not present in backend/models/")
    prev_dir = config.MODELS_DIR
    config.MODELS_DIR = REAL_MODELS_DIR
    registry.reload_models()
    try:
        yield
    finally:
        config.MODELS_DIR = prev_dir
        registry.reload_models()


def test_all_four_onnx_models_load(live_models):
    for name in registry.MODEL_NAMES:
        m = registry.get_model(name)
        assert m.loaded, f"model {name} failed to load"
        assert len(m.labels) >= 1
        assert m.input_size > 0
        assert m.temperature > 0
        assert 0.0 < m.threshold < 1.0


def test_live_classifiers_and_temperature_scaling(live_models):
    img = make_wound_image(wound_radius_px=80)
    for name in ("wound_type", "burn_degree", "ulcer_stage"):
        m = registry.get_model(name)
        res = registry.classify(name, img, tta=True)
        assert res is not None
        label, conf = res
        assert label in m.labels
        assert 0.0 <= conf <= 1.0 and not np.isnan(conf)

        # Verify temperature scaling modulates probability without NaN
        prev_t = m.temperature
        try:
            m.temperature = 2.0
            res_warm = registry.classify(name, img, tta=True)
            assert res_warm is not None
            _, conf_warm = res_warm
            assert 0.0 <= conf_warm <= 1.0 and not np.isnan(conf_warm)
            if conf < 0.9999:
                assert conf_warm <= conf + 1e-4
        finally:
            m.temperature = prev_t


def test_live_segmentation_shape_and_values(live_models):
    img = make_wound_image(wound_radius_px=80, size=(360, 480))
    mask = registry.segment(img)
    assert mask is not None
    assert mask.shape == (360, 480)
    assert mask.dtype == np.uint8
    assert set(np.unique(mask).tolist()).issubset({0, 255})


def test_analyze_normal_skin_fast_path(monkeypatch):
    img = make_wound_image(wound_radius_px=60, size=(200, 200))

    # Case 1: Normal skin with segmentation unavailable (None -> fallback skipped)
    monkeypatch.setattr(registry, "classify", lambda _name, _img, tta=True: ("Normal", 0.92))
    monkeypatch.setattr(registry, "segment", lambda _img, threshold=None: None)
    res1 = analyze(img, Symptoms())
    assert res1.severity is None
    assert res1.area_px == 0
    assert res1.area_cm2 is None
    assert all(v == 0.0 for v in res1.tissue.values())
    assert res1.redness_delta is None
    assert any("normal skin detected" in f for f in res1.quality_flags)

    # Case 2: Normal skin with tiny (<0.1% area = <40 px on 200x200) noise mask
    tiny_mask = np.zeros((200, 200), dtype=np.uint8)
    tiny_mask[10:12, 10:12] = 255  # 4 pixels -> 0.01%
    monkeypatch.setattr(registry, "segment", lambda _img, threshold=None: tiny_mask.copy())
    res2 = analyze(img, Symptoms())
    assert res2.severity is None
    assert res2.area_px == 0
    assert res2.area_cm2 is None
    assert any("normal skin detected" in f for f in res2.quality_flags)
