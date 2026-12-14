# Kaggle Datasets & Self-Contained v3 Colab Notebooks

All four models in **WoundTrack** have their own self-contained Google Colab notebook in `notebooks/`. Each notebook handles automatic `kagglehub` data acquisition, **unsupervised deduplication** (MD5 + 8-way dihedral pHash + unlabeled embedding cosine clustering, with **zero k-NN label filtering**), **locked 85/15 group-stratified dev/test splitting**, **5-fold Stratified Group CV benchmarking across 2 architectures**, post-hoc calibration/thresholding, diagnostic visualizations, ONNX opset-17 export with CPU parity verification, and a one-click `<model>_colab_bundle.zip` download.

---

## 1. The 4 Self-Contained Notebooks

| Notebook | Model ID | Datasets | Benchmarked Architectures (5-Fold Group CV) | Colab GPU / Est. Cost |
|---|---|---|---|---|
| [01_M1_wound_type_classifier.ipynb](../notebooks/01_M1_wound_type_classifier.ipynb) | **M1 — Wound Type** | `ibrahimfateen/wound-classification` (10 normalized classes, deduplicated scenes) | `convnextv2_tiny` vs. `caformer_s18` (`288×288`) | L4 / A100 (~8–12 min, ~1.5–2 CU) |
| [02_M2_burn_degree_classifier.ipynb](../notebooks/02_M2_burn_degree_classifier.ipynb) | **M2 — Burn Degree** | `shubhambaid/skin-burn-dataset` (dual-context 384px train; 100% uncropped full-frame eval matching production) | `convnextv2_tiny` vs. `caformer_s18` (`384×384`) | L4 / A100 (~10–14 min, ~2 CU) |
| [03_M3_ulcer_stage_classifier.ipynb](../notebooks/03_M3_ulcer_stage_classifier.ipynb) | **M3 — Ulcer Stage** | `divyanshmahajan2311/pressure-ulcer-stagewise` (Stages I–IV, PIID + Medetec + Roboflow deduped) | `convnextv2_tiny` vs. `caformer_s18` (`288×288`) | L4 / A100 (~8–12 min, ~1.5–2 CU) |
| [04_M4_wound_segmentation.ipynb](../notebooks/04_M4_wound_segmentation.ipynb) | **M4 — Segmentation** | `leoscode/wound-segmentation-images` + optional `co2wounds/leprosy-chronic-wound` (`INCLUDE_CO2WOUNDS = True`) | `UnetPlusPlus(tu-convnext_tiny)` vs. `Segformer(mit_b2)` (`512×512`) | L4 / A100 (~15–22 min, ~3–5 CU) |

---

## 2. How to Run Each Notebook on Google Colab (One by One)

1. Open [Google Colab](https://colab.research.google.com) → **File → Upload notebook** → pick a notebook (`01` through `04`).
2. Set the runtime GPU: **Runtime → Change runtime type → L4** (or **A100**; T4 also works, slightly slower).
3. Ensure Kaggle credentials are available if any dataset requires auth (`~/.kaggle/kaggle.json` or Colab Secrets `KAGGLE_USERNAME` / `KAGGLE_KEY`). Optional: set `USE_GOOGLE_DRIVE = True` in Cell 2 to auto-backup bundles to Google Drive.
4. Click **Runtime → Run all**:
   - Downloads & audits dataset, removes duplicates across splits without label-based test filtering, exports `<model>_test_manifest.json`, and saves EDA/audit figures.
   - Runs 5-fold Stratified Group CV across both candidate backbones, tunes calibration temperature (`T`) or segmentation threshold (`thr`), evaluates once on the locked 15% test split, and generates all evaluation & Grad-CAM / boundary-error figures.
   - Exports `<model>.onnx` + `<model>.json` and triggers download of **`<model>_colab_bundle.zip`**.
5. Extract each `<model>_colab_bundle.zip`:
   - Copy `<model>.onnx` and `<model>.json` into `backend/models/`
   - Copy `<model>_test_manifest.json` and `*.png` into `results/`
   - Run `uv run --directory backend pytest -v` and `uv run --directory backend python ../notebooks/evaluate_all_models.py` to refresh the unified report in `results/MODEL_EVALUATION_REPORT.md` and verify live ONNX inference.

---

## 3. Deployed v3 Benchmark Summary (Locked 15% Held-Out Test Splits)

| Model | Selected Backbone | 5-Fold CV Mean | Locked Test Score | Notes |
|---|---|---|---|---|
| **M1 — Wound Type** | `caformer_s18.sail_in22k_ft_in1k_384` | `85.72% ± 1.70%` Acc (`0.8833` F1) | **80.73% Acc** (`0.8342` Macro F1, `n=218`) | Temperature `T=0.8154` |
| **M2 — Burn Degree** | `caformer_s18.sail_in22k_ft_in1k_384` | `82.24% ± 3.12%` Acc (`0.8146` F1) | **79.74% Acc** (`0.7894` F1, `0.7856` QWK, `n=153`) | 100% uncropped full-frame test eval (`T=1.2515`) |
| **M3 — Ulcer Stage** | `caformer_s18.sail_in22k_ft_in1k_384` | `79.27% ± 3.21%` Acc (`0.7949` F1) | **78.54% Acc** (`0.7888` F1, `0.8535` QWK, `n=205`) | `97.56%` within ±1 stage, `ECE 0.1168 → 0.0528` (`T=1.3955`) |
| **M4 — Segmentation** | `segformer_mit_b2` | `0.8859 ± 0.0033` FG Dice | **0.8905 FG Dice** (`0.8207` IoU, `n=398`) | `FUSeg 0.8593`, `WSNET 0.9069`, `Medetec 0.9333` vs. `0.1460` fallback (`thr=0.40`) |
