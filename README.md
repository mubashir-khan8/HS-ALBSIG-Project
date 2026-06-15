# DTM Team 13 — MVTec AD Pill Classification

**Module:** Digital Technology and Management — Dr.-Ing. Florian Liebgott
**Institution:** Hochschule Albstadt-Sigmaringen
**Team:** 13

Binary image classification on the MVTec AD **pill** category, comparing a
dense neural network (MLP) and a convolutional neural network (CNN),
implemented in PyTorch with MLflow for experiment tracking. CPU only.

---

## Team & contributions

| Member | Hyperparameter | Sweep script | Paper section |
|---|---|---|---|
| Simelia Salvo | Learning rate | `src/sweep_lr.py` | `paper/lr_section_Simelia.docx` |
| Mubashar Khan | Dropout / regularisation | `src/sweep_dropout.py` | `paper/dropout_section_Khan.docx` |
| Harun Kazija | Batch size | `src/sweep_batch.py` | `paper/batch_section_Harun.docx` |
| Rayhanul Kabir | Optimiser choice | `src/sweep_optimizer.py` | `paper/optimizer_section_Rayhanul.docx` |

Each `.py` source file in `src/` carries a "Contributors:" header that names
its author. The assembled project paper is `paper/Team13_Project_Term_Paper.docx`;
its Author Contributions table on page 2 cross-references the per-section authors.

---

## Quick start

Requires Python 3.10+. From a fresh clone:

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python verify_env.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python verify_env.py
```

A green `ALL CHECKS PASSED` from `verify_env.py` means the environment is ready.

---

## Data

This repository does **not** include the dataset. Download MVTec AD,
extract the **pill** category, and place it at `data/pill/`:

```
data/pill/
├── train/good/
├── test/good/
├── test/<defect_1>/
├── test/<defect_2>/
└── ground_truth/    (unused)
```

> **Important** — per the project brief (slide 0-6), do *not* use the
> dataset's original train/test split. We re-label as:
>
> - `ok`     ← `train/good` ∪ `test/good`
> - `not ok` ← every other `test/*` subfolder combined
>
> then split that unified set stratified 70/15/15 with a fixed seed (42).
> Implemented in `src/data.py`, validated by `src/inspect_data.py`.

After placing the data, confirm the layout:

```bash
python -m src.inspect_data
```

Should report **434 images total (293 ok, 141 not_ok, 7 defect classes)** and
write `outputs/figures/data_overview.png` (montage used in the paper).

---

## How to run

```bash
# Quick smoke test (2 epochs)
python -m src.train --model cnn --epochs 2 --patience 99 --tag smoke

# Baseline runs (each ~3 min on CPU)
python -m src.train --model cnn --epochs 30 --tag Khan --run-name cnn_baseline
python -m src.train --model mlp --epochs 30 --tag Khan --run-name mlp_baseline

# The four team hyperparameter sweeps
python -m src.sweep_dropout                # Khan      — 12 runs, ~50 min
python -m src.sweep_lr                     # Simelia   — 10 runs, ~40 min
python -m src.sweep_batch                  # Harun     — 10 runs, ~40 min
python -m src.sweep_optimizer              # Rayhanul  —  6 runs, ~25 min

# After a sweep has run, rebuild the table + analysis figure from MLflow
python -m src.sweep_dropout --analyze
python -m src.sweep_lr --analyze
python -m src.sweep_batch --analyze
python -m src.sweep_optimizer --analyze

# Browse all runs in the MLflow UI
mlflow ui --backend-store-uri file:./mlruns
# then open http://localhost:5000
```

Every training run logs parameters, per-epoch loss + accuracy, final
precision/recall/F1/ROC-AUC, the best-epoch model weights, a confusion
matrix, a ROC curve, training curves and a misclassifications grid — all
to MLflow under the experiment named in the command, tagged with the
contributor name.

---

## Reproduce everything from scratch

`reproduce.sh` is the examiner's proof of reproducibility:

```bash
./reproduce.sh                # default = --quick (~3 min, env + smoke)
./reproduce.sh --baselines    # MLP + CNN baselines (~12 min)
./reproduce.sh --full         # all 4 sweeps + rebuilt Word docs (~3 hours)
./reproduce.sh --rebuild-docs # rebuild .docx files from existing CSVs
```

On Windows, run from Git Bash (or any POSIX shell). The script auto-detects
the project's `.venv` Python.

---

## Repository structure

```
dtm-team13/
├── README.md                            ← this file
├── PRE_SUBMISSION_CHECKLIST.md          ← walk through before each deadline
├── reproduce.sh                         ← end-to-end reproducibility script
├── requirements.txt
├── verify_env.py                        ← environment sanity check
├── .gitignore
├── data/pill/                           ← MVTec AD pill (not committed)
├── src/
│   ├── config.py                        ← seeds, paths, image sizes
│   ├── data.py                          ← custom ok/not-ok split + DataLoaders   (Khan)
│   ├── inspect_data.py                  ← dataset sanity + montage figure         (Khan)
│   ├── models.py                        ← MLP and CNN definitions                 (Khan)
│   ├── train.py                         ← training loop with MLflow logging       (Khan)
│   ├── evaluate.py                      ← metrics + diagnostic plots              (Khan)
│   ├── sweep_dropout.py                 ← dropout sweep                           (Khan)
│   ├── sweep_lr.py                      ← learning-rate sweep                     (Simelia)
│   ├── sweep_batch.py                   ← batch-size sweep                        (Harun)
│   └── sweep_optimizer.py               ← optimiser-choice sweep                  (Rayhanul)
├── notebooks/
│   └── exploration.ipynb                ← placeholder notebook
├── outputs/
│   ├── figures/
│   │   ├── data_overview.png            ← dataset montage (from inspect_data)
│   │   ├── dropout_sweep/               ← Khan's analysis figure + CSV
│   │   ├── lr_sweep/                    ← Simelia's analysis figure + CSV
│   │   ├── batch_sweep/                 ← Harun's analysis figure + CSV
│   │   ├── optimizer_sweep/             ← Rayhanul's analysis figure + CSV
│   │   └── <per-run-name>/              ← confusion matrix, ROC, training curves
│   └── models/                          ← best-epoch .pt weights per run
├── mlruns/                              ← MLflow tracking (not committed)
└── paper/
    ├── Team13_Project_Term_Paper.docx                ← assembled 12-page submission
    ├── dropout_section_Khan.docx                     ← Khan's individual 1–2 pages
    ├── lr_section_Simelia.docx                       ← Simelia's individual section
    ├── batch_section_Harun.docx                      ← Harun's individual section
    ├── optimizer_section_Rayhanul.docx               ← Rayhanul's individual section
    ├── *_analysis.md                                 ← reasoning notes per teammate
    ├── build_*.js                                    ← reproducible Word-doc builders
    ├── Team13_Anomaly_Detection_Slides.pptx          ← presentation slides
    ├── Team13_Anomaly_Detection_Term_Paper.docx      ← presentation term paper
    └── README.md                                     ← paper folder index
```

---

## MLflow experiments

After running the four sweeps the `mlruns/` folder contains, browseable
with `mlflow ui`:

| Experiment name              | Runs | Contributor |
|------------------------------|------|-------------|
| `cnn-baseline`               | 1    | Khan        |
| `mlp-baseline`               | 1    | Khan        |
| `dropout-sweep-Khan`         | 12   | Khan        |
| `lr-sweep-Simelia`           | 10   | Simelia     |
| `batch-sweep-Harun`          | 10   | Harun       |
| `optimizer-sweep-Rayhanul`   | 6    | Rayhanul    |

Filter the MLflow UI by `tags.contributor` to verify per-teammate authorship
matches the Author Contributions table in the assembled paper.

---

## Deliverables & deadlines

| Date          | Deliverable                                      |
|---------------|--------------------------------------------------|
| 3 June 2026   | Presentation slides + presentation term paper    |
| 10/17/24 June | Presentations during lecture                     |
| 17 June 2026  | **Project code + project term paper**            |
| 1 July 2026   | Final individual interviews                      |



Presentation topic (Team 13): **Anomaly detection for time series data**
(distinct from the project topic by course design).
