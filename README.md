# WoundTrack — AI Wound Assessment & Healing Tracker

Full-stack Biomedical Data Acquisition prototype for longitudinal wound photography, calibrated area measurement, tissue & infection-risk screening, and clinical progress tracking.

> **Disclaimer:** WoundTrack is a decision-support and educational prototype — **not** a medical device and not a substitute for professional clinical diagnosis.

---

## Key Features

- **Two-Stage AI Classification (ONNX Runtime CPU):**
  - **M1 (`wound_type`)**: Classifies 10 wound categories (`Abrasions`, `Bruises`, `Burns`, `Cut`, `Diabetic Wounds`, `Laceration`, `Normal`, `Pressure Wounds`, `Surgical Wounds`, `Venous Wounds`) with temperature-scaled TTA softmax and a `Normal`-skin fast-path.
  - **M2 (`burn_degree`)** & **M3 (`ulcer_stage`)**: Automatically triggered when M1 predicts `Burns` (1st / 2nd / 3rd degree) or `Pressure Wounds` (Stages I–IV).
- **Deep Wound Segmentation (M4) + Classical Fallback:** `segformer_mit_b2` (`512×512`) predicts pixel-level wound masks; falls back gracefully to OpenCV Otsu segmentation if ONNX weights are absent.
- **2 cm ArUco Scale Calibration & Preflight Quality Checks:** Detects a printed `DICT_4X4_50` (ID `0`) 2 cm ArUco marker beside the wound to convert mask pixels to calibrated area (`cm²`), alongside Laplacian blur and exposure checks.
- **Tissue Composition & Infection-Risk Screening:** Estimates HSV tissue proportions (granulation / slough / necrosis / other) inside the mask and combines periwound CIE Lab `Δa*` redness with a 6-item symptom checklist into `low` / `medium` / `high` infection risk.
- **Longitudinal Healing Tracking & Clinical Alerts:** Plots area-over-time trajectories (Recharts), flags stalled healing on chronic wounds (`< 40%` area reduction after 4 weeks, Sheehan et al.), and detects worsening acute wounds.
- **Guided Scan Wizard, Demo Seeder & PDF Export:** Includes a 4-step camera/upload wizard (`/scan`), built-in 3-patient demo seeding (`POST /api/demo/seed`), printable 2 cm marker (`/guide`), and downloadable ReportLab clinical PDF reports (`/api/wounds/{id}/report.pdf`).

---

## Deployed Model Performance (v3)

All four models were trained on Google Colab with unsupervised deduplication (`MD5` + 8-way dihedral `pHash` + unlabeled embedding cosine clustering), 5-fold Stratified Group CV on an 85% development split, out-of-fold calibration/thresholding, and a single locked evaluation on the held-out 15% test split. Full tables, confusion matrices, Grad-CAM error galleries, and boundary analyses are in [`results/MODEL_EVALUATION_REPORT.md`](results/MODEL_EVALUATION_REPORT.md).

![WoundTrack Model Performance Comparison](results/model_performance_comparison.png)

| Model / Objective | Backbone | Input | 5-Fold CV | Locked 15% Test Performance | CPU Single-Pass |
|---|---|---|---|---|---|
| **M1 — Wound Type** (10 classes) | `caformer_s18.sail_in22k_ft_in1k_384` | `288×288` | `85.72% ± 1.70%` Acc (`0.8833` F1) | **80.73%** Acc · **0.8342** Macro F1 (`n=218`, `T=0.8154`) | `126.72 ms` |
| **M2 — Burn Degree** (3 classes) | `caformer_s18.sail_in22k_ft_in1k_384` | `384×384` | `82.24% ± 3.12%` Acc (`0.8146` F1) | **79.74%** Acc · **0.7894** F1 · **0.7856** QWK (`n=153`, `T=1.2515`) | `279.06 ms` |
| **M3 — Ulcer Stage** (4 classes) | `caformer_s18.sail_in22k_ft_in1k_384` | `288×288` | `79.27% ± 3.21%` Acc (`0.7949` F1) | **78.54%** Acc · **0.7888** F1 · **0.8535** QWK · **97.56%** ±1-stage (`n=205`, `T=1.3955`) | `115.10 ms` |
| **M4 — Segmentation** (binary) | `segformer_mit_b2` | `512×512` | `0.8859 ± 0.0033` FG Dice | **0.8905 FG Dice** (`0.8207` IoU vs. `0.1460` fallback, `n=398`, `thr=0.40`) | `558.88 ms` |
| **O5 — Calibrated Area (cm²)** | ArUco `DICT_4X4_50` (ID `0`) | Full frame | — | **1.90% MAPE** (Max `2.02%`, synthetic 12-circle verification) | **1131.54 ms** end-to-end `analyze()` |

---

## Repository Structure

```
WoundTrack/
├── PROJECT_PLAN.md              # Original course proposal, architecture, and objectives
├── README.md                    # Project overview and setup guide
├── data/
│   └── README.md                # Kaggle dataset slugs, Colab execution, and bundle extraction guide
├── notebooks/                   # Self-contained v3 Google Colab training notebooks + evaluation suite
│   ├── 01_M1_wound_type_classifier.ipynb
│   ├── 02_M2_burn_degree_classifier.ipynb
│   ├── 03_M3_ulcer_stage_classifier.ipynb
│   ├── 04_M4_wound_segmentation.ipynb
│   └── evaluate_all_models.py
├── results/                     # Locked test manifests, evaluation figures, and MODEL_EVALUATION_REPORT.md
├── backend/                     # FastAPI + OpenCV + ONNX Runtime + SQLite + ReportLab (uv project)
│   ├── app/
│   │   ├── main.py, config.py, db.py, schemas.py
│   │   ├── routers/             # patients, wounds, assessments, system (health, models, demo seed, marker)
│   │   ├── ml/                  # ONNX Runtime registry + TTA/temperature/threshold inference
│   │   ├── cv/                  # ArUco calibration, blur/exposure, HSV tissue, Lab redness, Otsu fallback
│   │   └── services/            # analysis pipeline, tracking, infection risk, care tips, PDF report, demo seed
│   ├── models/                  # Tracked <model>.json metadata + git-ignored <model>.onnx weights
│   └── tests/                   # Unit, CV, API, and live ONNX integration tests (27 tests)
└── frontend/                    # React 19 + Vite + TypeScript + Tailwind CSS v4 + Recharts
    └── src/
```

---

## Quick Start (Local Development)

### 1. Start the FastAPI Backend
Requires Python 3.12+ and [`uv`](https://docs.astral.sh/uv/):

```powershell
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

Run automated tests and linter checks:

```powershell
cd backend
uv run pytest -q
uv run ruff check app tests
```

### 2. Start the React Frontend
Requires Node.js 20+:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` (Vite proxies `/api` and `/files` to `http://127.0.0.1:8000`).

To run a production TypeScript + Vite build check:

```powershell
npm --prefix frontend run build
```

### 3. Seed Demo Data
On first launch, click the demo seed button in the UI (or call `POST /api/demo/seed`) to populate 3 multi-week clinical demo cases (Healing Burn, Stalled Pressure Ulcer, and High Infection Risk).

---

## Trained ONNX Model Weights

The four `<model>.json` metadata configs (`wound_type`, `burn_degree`, `ulcer_stage`, `segmentation`) are tracked in [`backend/models/`](backend/models/), while the `.onnx` weight files (~97–99 MB each) are excluded via `.gitignore` to keep the repository lightweight for GitHub.

- **Option A — Re-train on Google Colab:** Follow [`data/README.md`](data/README.md) to run the 4 self-contained Colab notebooks and copy the exported `.onnx` + `.json` files into `backend/models/`.
- **Option B — Download pre-trained weights:** Download the four `.onnx` files (`wound_type.onnx`, `burn_degree.onnx`, `ulcer_stage.onnx`, `segmentation.onnx`) from [Release `v1.0.0`](https://github.com/Karim-Zeyada/WoundTrack/releases/tag/v1.0.0) and place them in `backend/models/` alongside the tracked `.json` metadata files.
- **No-weights fallback:** If `.onnx` files are not present in `backend/models/`, the backend automatically falls back to classical OpenCV segmentation so the web app, calibration, tissue/redness analysis, tracking, and PDF export still work out of the box.
