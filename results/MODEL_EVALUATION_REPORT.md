# WoundTrack — Model Evaluation Report

## 1. Executive Summary (Baseline v1 vs. Current Deployed Models)

| Model | Target (`PROJECT_PLAN.md`) | Baseline (v1) | Deployed Model (`backend/models/*.json`) | Architecture & Split Protocol |
|---|---|---|---|---|
| **M1 — Wound Type** (10 classes) | Acc ≥ **85.0%** | 94.10% (F1: 0.9569) | **80.73%** Acc (F1: **0.8342** · 5-Fold CV F1: 0.8833±0.0130) | `caformer_s18.sail_in22k_ft_in1k_384` · `unsupervised_md5_dihedral_phash6_emb095_group_stratified_85_15` |
| **M2 — Burn Degree** (3 classes) | Acc ≥ **80.0%** | 71.74% (F1: 0.7068) | **79.74%** Acc (F1: **0.7894** · QWK: 0.7856 · 5-Fold CV F1: 0.8146±0.0289) | `caformer_s18.sail_in22k_ft_in1k_384` · `unsupervised_md5_dihedral_phash6_emb095_group_stratified_85_15` |
| **M3 — Ulcer Stage** (4 classes) | Acc ≥ **75.0%** | 64.76% (F1: 0.6471) | **78.54%** Acc (F1: **0.7888** · QWK: 0.8535 · 5-Fold CV F1: 0.7949±0.0302) | `caformer_s18.sail_in22k_ft_in1k_384` · `unsupervised_md5_dihedral_phash6_emb095_group_stratified_85_15` |
| **M4 — Segmentation** (binary) | Dice ≥ **0.8000** | 0.8612 Dice | **0.8905 FG Dice** (0.8207 IoU · 5-Fold CV FG-Dice: 0.8859±0.0033) vs. Fallback `0.1460` | `segformer_mit_b2` · `unsupervised_md5_dihedral_phash6_emb096_cohort_group_stratified_85_15` |
| **O5 — Calibrated Area (cm²)** | MAPE < **10.0%** | — | **MAPE = 1.90%** (Max = 2.02%) | Synthetic 12-circle ArUco verification *(pair with printed-shape photo test)* |

> **Methodology Note:** All four deployed v3 models (`M1`–`M4`) use strict unsupervised deduplication (`MD5` + 8-way dihedral `pHash` + unlabeled embedding similarity), 5-fold Stratified Group CV on 85% Dev, OOF calibration/thresholding, and a single unbiased evaluation on locked 15% held-out test splits (`*_test_manifest.json`). M2 evaluates 100% on full uncropped frames matching production `analyze()`.

---

## 2. CPU ONNX Runtime Inference Latency

| Component | CPU Latency (ms) |
|---|---|
| `wound_type.onnx` (single pass) | `126.72 ms` |
| `burn_degree.onnx` (single pass) | `279.06 ms` |
| `ulcer_stage.onnx` (single pass) | `115.10 ms` |
| `segmentation.onnx` (single pass) | `558.88 ms` |
| **Full End-to-End `analyze()` Pipeline** | **`1131.54 ms`** |

---

## 3. Generated Visual Artifacts in `results/`

- `model_performance_comparison.png`: Baseline (v1) vs. Deployed v3 vs. Project Target chart.
- `area_calibration_benchmark.png`: Objective O5 synthetic ArUco calibrated area (`cm²`) accuracy & error chart.
- `wound_type_cv_comparison.png`, `burn_degree_cv_comparison.png`, `ulcer_stage_cv_comparison.png`, `segmentation_cv_comparison.png`: 5-fold Stratified Group CV learning curves and backbone comparisons.
- `wound_type_evaluation.png`, `burn_degree_evaluation.png`, `ulcer_stage_evaluation.png`, `segmentation_evaluation.png`: Locked held-out test confusion matrices, ROC/AUC, per-cohort & quartile breakdowns, and threshold sweeps.
- `wound_type_gradcam_errors.png`, `burn_degree_gradcam_errors.png`, `ulcer_stage_gradcam_errors.png`: Held-out test Grad-CAM (correct vs. misclassified error gallery).
- `segmentation_error_gallery.png`: Held-out test TP/FP/FN boundary-error overlays (best, median, hardest).
