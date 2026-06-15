"""
config.py — Project-wide constants.

All hard-coded choices live here so every script reads the same values
and we can reproduce a run by just looking at this file + the MLflow
parameters logged for the run.

Contributors:
    - [TODO]: tuned IMG_SIZE_* after first profiling on CPU
"""

from pathlib import Path

# ---------------------------------------------------------------- paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR     = PROJECT_ROOT / "data" / "pill"
OUTPUT_DIR   = PROJECT_ROOT / "outputs"
FIGURES_DIR  = OUTPUT_DIR / "figures"
MODELS_DIR   = OUTPUT_DIR / "models"
MLRUNS_DIR   = PROJECT_ROOT / "mlruns"

for _d in (OUTPUT_DIR, FIGURES_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- reproducibility
# A single seed used by random, numpy and torch. Logged with every MLflow run.
SEED = 42

# ---------------------------------------------------------------- data split
# Stratified split fractions (must sum to 1.0).
TRAIN_FRAC = 0.70
VAL_FRAC   = 0.15
TEST_FRAC  = 0.15

# Label string -> integer mapping. "ok"=0 keeps the positive class
# (defects) at index 1 — convenient for ROC-AUC and recall reporting.
LABEL_TO_IDX = {"ok": 0, "not_ok": 1}
IDX_TO_LABEL = {v: k for k, v in LABEL_TO_IDX.items()}

# ---------------------------------------------------------------- image sizes
# Two sizes — MLP works on flattened pixels, so a smaller image keeps
# the input layer reasonable. The CNN benefits from more spatial detail.
# Both chosen with the CPU budget in mind.
IMG_SIZE_MLP = 64    #  64*64*3 = 12 288 input features
IMG_SIZE_CNN = 128

# Normalization stats — placeholder ImageNet values. Replace with
# pill-dataset-specific mean/std once data.py computes them.
NORM_MEAN = (0.485, 0.456, 0.406)
NORM_STD  = (0.229, 0.224, 0.225)

# ---------------------------------------------------------------- training defaults
BATCH_SIZE_DEFAULT = 32
NUM_EPOCHS_DEFAULT = 30
LR_DEFAULT         = 1e-3
EARLY_STOP_PATIENCE = 5    # epochs with no val-loss improvement

# DataLoader workers. 0 = main process only; safest on Windows.
NUM_WORKERS = 0
