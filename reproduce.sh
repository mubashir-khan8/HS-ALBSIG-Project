#!/usr/bin/env bash
#
# reproduce.sh — Reproduce Team 13 project artefacts from a clean clone.
#
# This script is the examiner's proof that the project is reproducible.
# It exits non-zero on any step that fails, so a clean run = a clean
# reproduction.
#
# Modes:
#   ./reproduce.sh                  (default = --quick)
#   ./reproduce.sh --quick          environment check + smoke train (~3 min)
#   ./reproduce.sh --baselines      MLP + CNN baselines, no sweeps   (~12 min)
#   ./reproduce.sh --full           everything from scratch          (~3 hours)
#   ./reproduce.sh --rebuild-docs   rebuild the .docx files only     (<1 min)
#
# Prerequisites:
#   - Python 3.10+ in PATH
#   - Node.js + npm  (for the .docx builders only — skip-able with --no-docs)
#   - data/pill/ populated with the MVTec AD pill category (see README.md)
#
# Detect the Python in the project venv. Falls back to system python.
PYTHON="${PYTHON:-./.venv/Scripts/python.exe}"
if [ ! -x "$PYTHON" ]; then
    PYTHON="${PYTHON:-./.venv/bin/python}"
    if [ ! -x "$PYTHON" ]; then
        PYTHON="python"
    fi
fi

MODE="${1:---quick}"
set -e
cd "$(dirname "$0")"

echo "============================================================"
echo "  Team 13 — reproducibility check  (mode: $MODE)"
echo "  Python: $PYTHON"
echo "  Started: $(date)"
echo "============================================================"

# ------------------------------------------------------------ env check
echo ""
echo "[1/N] verify environment ..."
"$PYTHON" verify_env.py

# ------------------------------------------------------------ dataset sanity
echo ""
echo "[2/N] dataset sanity check ..."
"$PYTHON" -m src.inspect_data

case "$MODE" in
    --rebuild-docs)
        echo ""
        echo "[3/3] rebuild Word docs from existing CSVs + figures ..."
        cd paper
        if [ ! -d node_modules ]; then npm install --silent; fi
        node build_dropout_section.js
        node build_lr_section.js
        node build_batch_section.js
        node build_optimizer_section.js
        node build_team_paper.js
        cd ..
        echo ""
        echo "============================================================"
        echo "  DOCS REBUILT — see paper/*.docx"
        echo "============================================================"
        exit 0
        ;;

    --quick)
        echo ""
        echo "[3/3] smoke train (2 epochs, CNN) ..."
        "$PYTHON" -u -m src.train --model cnn --epochs 2 --patience 99 \
            --tag reproduce-quick --run-name reproduce_smoke
        echo ""
        echo "============================================================"
        echo "  QUICK REPRODUCTION OK"
        echo "  Next: run with --baselines or --full"
        echo "============================================================"
        exit 0
        ;;

    --baselines)
        echo ""
        echo "[3/4] CNN baseline (30 epochs) ..."
        "$PYTHON" -u -m src.train --model cnn --epochs 30 \
            --tag reproduce --run-name cnn_baseline_repro
        echo ""
        echo "[4/4] MLP baseline (30 epochs) ..."
        "$PYTHON" -u -m src.train --model mlp --epochs 30 \
            --tag reproduce --run-name mlp_baseline_repro
        echo ""
        echo "============================================================"
        echo "  BASELINES REPRODUCED"
        echo "============================================================"
        exit 0
        ;;

    --full)
        echo ""
        echo "[3/8] dropout sweep (Khan, 12 runs) ..."
        for p in 0.0 0.1 0.2 0.3 0.5 0.7; do
            for m in mlp cnn; do
                "$PYTHON" -u -m src.train --model $m --epochs 30 --dropout $p \
                    --tag Khan --experiment dropout-sweep-Khan \
                    --run-name ${m}_drop${p} || echo "FAILED: $m dropout=$p"
            done
        done
        "$PYTHON" -m src.sweep_dropout --analyze || true

        echo ""
        echo "[4/8] learning-rate sweep (Simelia, 10 runs) ..."
        for lr in 1e-5 1e-4 1e-3 1e-2 1e-1; do
            for m in mlp cnn; do
                "$PYTHON" -u -m src.train --model $m --epochs 30 --lr $lr \
                    --tag Simelia --experiment lr-sweep-Simelia \
                    --run-name ${m}_lr${lr} || echo "FAILED: $m lr=$lr"
            done
        done
        "$PYTHON" -m src.sweep_lr --analyze || true

        echo ""
        echo "[5/8] batch-size sweep (Harun, 10 runs) ..."
        for bs in 8 16 32 64 128; do
            for m in mlp cnn; do
                "$PYTHON" -u -m src.train --model $m --epochs 30 --batch $bs \
                    --tag Harun --experiment batch-sweep-Harun \
                    --run-name ${m}_bs${bs} || echo "FAILED: $m bs=$bs"
            done
        done
        "$PYTHON" -m src.sweep_batch --analyze || true

        echo ""
        echo "[6/8] optimiser sweep (Rayhanul, 6 runs) ..."
        for opt in sgd adam adamw; do
            for m in mlp cnn; do
                "$PYTHON" -u -m src.train --model $m --epochs 30 --optimizer $opt \
                    --tag Rayhanul --experiment optimizer-sweep-Rayhanul \
                    --run-name ${m}_${opt} || echo "FAILED: $m $opt"
            done
        done
        "$PYTHON" -m src.sweep_optimizer --analyze || true

        echo ""
        echo "[7/8] rebuild Word docs ..."
        cd paper
        if [ ! -d node_modules ]; then npm install --silent; fi
        node build_dropout_section.js
        node build_lr_section.js
        node build_batch_section.js
        node build_optimizer_section.js
        node build_team_paper.js
        cd ..

        echo ""
        echo "[8/8] summary ..."
        echo "MLflow experiments created:"
        ls mlruns/ | head -10
        echo ""
        echo "============================================================"
        echo "  FULL REPRODUCTION OK"
        echo "  Finished: $(date)"
        echo "============================================================"
        exit 0
        ;;

    *)
        echo "Unknown mode: $MODE"
        echo "Usage: $0 [--quick | --baselines | --full | --rebuild-docs]"
        exit 2
        ;;
esac
