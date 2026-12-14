"""Loads ONNX models exported from the Colab notebooks.

Each model lives in backend/models/ as two files written by the notebook:
    <name>.onnx   the network
    <name>.json   {"labels": [...], "input_size": 224, "mean": [...], "std": [...]}

Missing models are reported as not loaded; the pipeline then uses fallbacks.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import cv2
import numpy as np

from app import config

log = logging.getLogger(__name__)

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

MODEL_NAMES = ("wound_type", "burn_degree", "ulcer_stage", "segmentation")


@dataclass
class OnnxModel:
    name: str
    path: Path
    labels: list[str] = field(default_factory=list)
    input_size: int = 224
    mean: list[float] = field(default_factory=lambda: list(IMAGENET_MEAN))
    std: list[float] = field(default_factory=lambda: list(IMAGENET_STD))
    temperature: float = 1.0
    threshold: float = 0.5
    metric_summary: str | None = None
    session: object | None = None

    @property
    def loaded(self) -> bool:
        return self.session is not None

    def preprocess(self, image_bgr: np.ndarray) -> np.ndarray:
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (self.input_size, self.input_size), interpolation=cv2.INTER_AREA)
        x = resized.astype(np.float32) / 255.0
        x = (x - np.array(self.mean, dtype=np.float32)) / np.array(self.std, dtype=np.float32)
        return np.transpose(x, (2, 0, 1))[None, ...]  # 1x3xHxW

    def run(self, image_bgr: np.ndarray) -> np.ndarray:
        if self.session is None:
            raise RuntimeError(f"model '{self.name}' is not loaded")
        input_name = self.session.get_inputs()[0].name
        return self.session.run(None, {input_name: self.preprocess(image_bgr)})[0]


def _load(name: str) -> OnnxModel:
    onnx_path = config.MODELS_DIR / f"{name}.onnx"
    meta_path = config.MODELS_DIR / f"{name}.json"
    model = OnnxModel(name=name, path=onnx_path)

    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        model.labels = list(meta.get("labels", []))
        model.input_size = int(meta.get("input_size", model.input_size))
        model.mean = list(meta.get("mean", model.mean))
        model.std = list(meta.get("std", model.std))
        model.temperature = max(1e-3, float(meta.get("temperature", 1.0)))
        model.threshold = float(meta.get("threshold", 0.5))
        if "test_fg_dice" in meta:
            model.metric_summary = f"{float(meta['test_fg_dice']):.3f} FG Dice"
        elif "test_dice" in meta:
            model.metric_summary = f"{float(meta['test_dice']):.3f} Dice"
        elif "test_acc" in meta:
            model.metric_summary = f"{float(meta['test_acc']) * 100:.1f}% Acc"

    if onnx_path.exists():
        try:
            import onnxruntime as ort

            model.session = ort.InferenceSession(
                str(onnx_path), providers=["CPUExecutionProvider"]
            )
            log.info("loaded model %s", name)
        except Exception:  # noqa: BLE001 - a broken model must not crash the API
            log.exception("failed to load model %s", name)
    return model


@cache
def get_model(name: str) -> OnnxModel:
    return _load(name)


def reload_models() -> None:
    get_model.cache_clear()


def softmax(logits: np.ndarray) -> np.ndarray:
    z = logits - logits.max()
    e = np.exp(z)
    return e / e.sum()


def classify(name: str, image_bgr: np.ndarray, *, tta: bool = True) -> tuple[str, float] | None:
    """Top-1 (label, probability) with optional 2-view flip TTA, or None if unavailable."""
    model = get_model(name)
    if not model.loaded or not model.labels:
        return None
    temp = max(1e-3, model.temperature)
    probs = softmax(model.run(image_bgr).reshape(-1) / temp)
    if tta:
        flipped = cv2.flip(image_bgr, 1)
        probs = 0.5 * (probs + softmax(model.run(flipped).reshape(-1) / temp))
    idx = int(np.argmax(probs))
    return model.labels[idx], round(float(probs[idx]), 4)


def segment(image_bgr: np.ndarray, threshold: float | None = None) -> np.ndarray | None:
    """Wound mask (uint8 0/255, original size) or None if the model is not available."""
    model = get_model("segmentation")
    if not model.loaded:
        return None
    thr = model.threshold if threshold is None else threshold
    logits = model.run(image_bgr).reshape(model.input_size, model.input_size)
    prob = 1.0 / (1.0 + np.exp(-np.clip(logits, -40.0, 40.0)))
    mask = (prob > thr).astype(np.uint8) * 255
    h, w = image_bgr.shape[:2]
    return cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
