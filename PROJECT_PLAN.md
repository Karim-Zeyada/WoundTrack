# WoundTrack — AI Wound Assessment & Healing Tracker

**Course:** Biomedical Data Acquisition  **Team:** 3 members  **Duration:** ~7 weeks
**Stack:** Python (FastAPI + OpenCV + ONNX Runtime) · React (Vite + TypeScript + Tailwind) · Models trained on Google Colab with Kaggle datasets

---

## 1. Problem Statement

People with wounds, from everyday injuries (cuts, burns, abrasions) to chronic ulcers (diabetic, pressure, venous), usually have no objective way to know at home whether a wound is healing or getting worse.

**WoundTrack** is a web app where the user photographs a wound with a small reference square beside it. The system then:

1. **Detects the wound type** (10 classes) and, for burns and pressure ulcers, **grades its severity**.
2. **Segments the wound** and measures its **real area in cm²**.
3. Estimates **tissue composition** (red granulation / yellow slough / black necrosis).
4. Computes an **infection-risk level** (periwound redness + symptom questionnaire).
5. **Tracks healing over time**, with a healing curve and a **"stalled healing" alert**.
6. Gives **care tips** for the wound type and exports a **PDF report** for the doctor.

> Decision-support / educational prototype, **not** a medical device.

## 2. Objectives & Success Metrics

| # | Objective | Metric (target) |
|---|---|---|
| O1 | Wound-type classifier (10 classes) | Accuracy ≥ 85%, macro-F1 reported |
| O2 | Burn-degree classifier (1st / 2nd / 3rd) | Accuracy ≥ 80% |
| O3 | Pressure-ulcer stage classifier (Stage 1–4) | Accuracy ≥ 75% |
| O4 | Wound segmentation | Dice ≥ 0.80 on the held-out test split |
| O5 | Calibrated area (cm²) | < 10% error on test photos of printed shapes with known area |
| O6 | Healing tracking + alert | Correct trend / alert on scripted test series |
| O7 | Full-stack app | Working end-to-end demo (upload → results → timeline → PDF) |

## 3. Datasets (all on Kaggle)

| Model | Kaggle dataset | Content | Slug |
|---|---|---|---|
| **M1 Wound type** | Wound Classification (Ibrahim Fateen) | 10 classes: Abrasions, Bruises, Burns, Cut, Diabetic Wounds, Laceration, Normal, Pressure Wounds, Surgical Wounds, Venous Wounds | `ibrahimfateen/wound-classification` ⚠️ verify |
| **M2 Burn degree** | Skin Burn Dataset | ~1,300 images, 1st / 2nd / 3rd degree (YOLO labels → convert to class folders) | `shubhambaid/skin-burn-dataset` |
| **M3 Pressure-ulcer stage** | Pressure Ulcer Stagewise | Stage 1–4 pressure injury images | `divyanshmahajan2311/pressure-ulcer-stagewise` |
| **M4 Segmentation** | Wound Segmentation Images | ~2,700 images + binary masks (Medetec + FUSeg + WSNET) | `leoscode/wound-segmentation-images` |

**Not trained (classical computer vision):** tissue composition (HSV colour rules inside the mask), periwound redness (Lab a\* channel), scale calibration (ArUco marker detection).

> **Week 1 check:** open each dataset page, confirm the slug, class folders, image counts and **license**, and record them in `data/README.md`.

## 4. System Architecture

```mermaid
flowchart LR
    U["User - React app"] -->|"photo + questionnaire"| API["FastAPI /api"]
    API --> Q["Quality check: blur, exposure"]
    Q --> CAL["ArUco marker -> px per cm"]
    Q --> M1["M1 Wound type ONNX"]
    M1 -->|"burn"| M2["M2 Burn degree"]
    M1 -->|"pressure"| M3["M3 Ulcer stage"]
    Q --> M4["M4 Segmentation ONNX"]
    M4 --> AREA["Area cm2"]
    M4 --> TIS["Tissue colour %"]
    M4 --> RED["Periwound redness"]
    RED --> INF["Infection risk"]
    AREA --> DB[("SQLite")]
    TIS --> DB
    INF --> DB
    DB --> TR["Healing trend + 40% alert"]
    TR --> PDF["PDF report"]
    API --> U
```

**Model workflow:** train in Colab (PyTorch + `timm` / `segmentation_models_pytorch`) → export to **ONNX** → copy to `backend/models/` → the backend loads it with **ONNX Runtime** (CPU only, no PyTorch needed in the backend).

Until a model is trained, the backend falls back gracefully: classical segmentation and a "model not trained yet" label for the classifiers. This lets frontend and backend work start in Week 1.

## 5. Features in Detail

| Feature | Method |
|---|---|
| Photo quality check | Variance of Laplacian (blur), mean brightness (exposure) |
| Scale calibration | Printed **2 cm ArUco marker** (`DICT_4X4_50`, id 0) placed beside the wound → px/cm. Without a marker the app reports area in px and relative % change only. |
| Area | `mask_pixels / (px_per_cm)²` |
| Tissue % | HSV rules inside the wound mask: red/pink = granulation, yellow/white = slough, dark/black = necrosis |
| Infection risk | Redness of a 15-px ring around the wound vs. skin farther away (Lab a\*) + questionnaire (pain ↑, warmth, swelling, pus, odour, fever) → Low / Medium / High |
| Healing tracking | Area-vs-time curve, % reduction from baseline, rate (cm²/week) |
| Stalled-healing alert | Chronic wounds: < 40% area reduction after 4 weeks (Sheehan et al., *Diabetes Care* 2003). Acute wounds: area increasing between 2 consecutive photos. |
| Care tips | Static, cited first-aid guidance per wound type + "see a doctor if…" red flags |
| PDF report | ReportLab: patient info, latest photo + mask, metrics table, healing chart, alerts |

## 6. Team Organization — Work Together with Weekly Rotation

Every member works on **every part** (ML / Backend / Frontend). To avoid stepping on each other's toes, each week **one owner per area** is responsible for that area's tasks and merges. The other members review.

- **Owner of the week** does that week's tasks in their area and opens Pull Requests.
- **Handover on Sunday:** the outgoing owner explains the area to the incoming owner in 15 minutes and updates the area's `README` notes.
- **Code review:** every PR needs 1 approval from another member.
- **Colab:** one shared Google Drive folder `WoundTrack/` with datasets, notebooks, and exported models.

Members: **A** = Team Leader, **B**, **C**

| Week | ML (Colab) | Backend (FastAPI / CV) | Frontend (React) | Milestone |
|---|---|---|---|---|
| 1 | **All together:** Kaggle accounts + API tokens, download datasets to Drive, verify licenses, run the repo locally | — | — | Proposal + setup done |
| 2 | **A:** M4 segmentation baseline | **B:** calibration + quality check + DB models | **C:** layout, patients list, new-assessment upload form | Segmentation baseline |
| 3 | **C:** M1 wound-type classifier | **A:** ONNX loading for M4/M1, tissue % + redness | **B:** results page, questionnaire | M1 trained |
| 4 | **B:** M2 burn + M3 ulcer-stage models | **C:** tracking service, 40% alert, care tips | **A:** timeline page + healing chart | All 4 models v1 |
| 5 | **A:** improve the weakest model, final evaluation | **B:** PDF report, two-stage routing M1 → M2/M3 | **C:** PDF download, error/empty/loading states | **End-to-end integration** |
| 6 | **C:** confusion matrices, Grad-CAM figures | **A:** tests, bug fixes | **B:** UI polish, accessibility pass | Feature freeze |
| 7 | **All together:** final report, slides, demo video, rehearsal | | | **Submission** |

By the end, each member has trained at least one model, built backend features, and built frontend screens.

## 7. Repository Structure

```
BDA Project/
├── PROJECT_PLAN.md          ← this file
├── README.md                ← how to run everything
├── data/README.md           ← Kaggle download instructions
├── notebooks/               ← Colab training notebooks (one per model)
├── backend/                 ← FastAPI + OpenCV + ONNX Runtime (uv project)
│   ├── app/
│   │   ├── main.py, config.py, db.py, schemas.py
│   │   ├── routers/         ← patients, wounds, assessments, reports
│   │   ├── ml/              ← ONNX model registry + inference
│   │   ├── cv/              ← calibration, quality, tissue, redness, fallback segmentation
│   │   └── services/        ← analysis pipeline, tracking, infection, care tips, PDF
│   ├── models/              ← exported .onnx files + labels JSON (git-ignored)
│   └── tests/
└── frontend/                ← React + Vite + TypeScript + Tailwind
```

## 8. Evaluation (for the Results section)

| Component | Metrics | Figures |
|---|---|---|
| M1, M2, M3 | Accuracy, precision/recall/F1 per class, macro-F1 | Confusion matrix, training curves, Grad-CAM examples |
| M4 | Dice, IoU on test split | Overlays (image / ground truth / prediction) |
| Area | Mean absolute % error vs. printed shapes of known area | Scatter: true vs. measured |
| System | End-to-end latency per photo | Screenshots of the app |

## 9. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Kaggle datasets are small or noisy (web-scraped) | Transfer learning (EfficientNet-B0), augmentation, de-duplicate images, stratified split |
| Class imbalance | Weighted loss / weighted sampler, report macro-F1 |
| Colab GPU limits / disconnects | Small models, 224 px (classifiers) / 256 px (segmentation), save checkpoints to Drive every epoch |
| Segmentation domain gap (dataset is mostly ulcers) | Report it as a limitation; the fallback classical segmentation is still shown |
| Merge conflicts from everyone touching everything | Weekly owner per area, short-lived branches, PR review |
| Scope creep | Priority order: M4 + area + tracking → M1 → M2/M3 → infection → PDF → tips |

## 10. Ethics

- Only public Kaggle datasets are used, under their licenses.
- No identifiable patient data is collected. Demo photos come from test splits or printed shapes.
- The app shows a clear disclaimer, and any "High" infection risk or stalled-healing alert tells the user to see a clinician.
