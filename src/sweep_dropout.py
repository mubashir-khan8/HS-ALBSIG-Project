"""
sweep_dropout.py — Khan's hyperparameter experiment.

Hyperparameter under study: dropout probability / regularization strength.
Connects to the syllabus topic "Overfitting and regularization".

Methodology
-----------
Sweep dropout in {0.0, 0.1, 0.2, 0.3, 0.5, 0.7} on BOTH the MLP and the CNN.
Everything else is held fixed so dropout is the only variable:
    lr=1e-3,  batch=32,  optimizer=adam,  epochs=30,
    patience=5,  seed=42,  augment=True.

That isolation is the point: any difference in test metrics across rows
comes from dropout alone, not from confounding factors.

Each (model, dropout) combination is logged as its own MLflow run in the
experiment "dropout-sweep-Khan", tagged contributor=Khan. After all 12
runs:

    - prints a comparison table to stdout
    - saves outputs/figures/dropout_sweep/results.csv
    - saves outputs/figures/dropout_sweep/analysis.png  (2 x 2 panel)

Expected story:
    CNN — overfits hard at dropout=0 (baseline showed val_loss cliff at
    epoch 13). Moderate dropout should close the train/val gap and improve
    F1. Diminishing or reversed returns at p >= 0.5.

    MLP — failed to learn even at dropout=0 (baseline F1 = 0). Extra
    dropout is unlikely to rescue it; the failure is inductive-bias
    related, not regularization-related. That null result is itself a
    defensible methodological observation.

Run with:
    python -m src.sweep_dropout

Total wall time: ~25-40 min on CPU.

Contributors:
    - Khan: entire file
"""

from __future__ import annotations
import argparse
import csv
from pathlib import Path
from typing import Dict, List

import matplotlib.pyplot as plt
import mlflow

from . import config
from .train import run_training


# ============================================================ sweep design

DROPOUT_VALUES = (0.0, 0.1, 0.2, 0.3, 0.5, 0.7)
MODELS = ("mlp", "cnn")
EXPERIMENT_NAME = "dropout-sweep-Khan"


def _build_args(model: str, dropout: float) -> argparse.Namespace:
    """Construct the args.Namespace that run_training() expects."""
    return argparse.Namespace(
        model=model,
        image_size=None,          # auto from config (64 for MLP, 128 for CNN)
        epochs=30,
        batch=32,
        patience=5,
        no_augment=False,
        lr=1e-3,
        dropout=dropout,
        optimizer="adam",
        seed=42,
        tag="Khan",
        experiment=EXPERIMENT_NAME,
        run_name=f"{model}_drop{dropout:.1f}",
    )


def sweep() -> List[Dict]:
    """Run the full sweep, collect per-run results."""
    results: List[Dict] = []
    total = len(MODELS) * len(DROPOUT_VALUES)
    counter = 0

    for model in MODELS:
        for p in DROPOUT_VALUES:
            counter += 1
            print("\n" + "=" * 72)
            print(f"[{counter}/{total}]  model={model.upper()}  dropout={p}")
            print("=" * 72 + "\n")

            args = _build_args(model, p)
            try:
                row = run_training(args)
                results.append(row)
            except Exception as e:                              # noqa: BLE001
                print(f"FAILED: {e!r}")
                results.append({
                    "model": model, "dropout": p, "error": str(e),
                })
    return results


# ============================================================ reload from MLflow

def load_results_from_mlflow() -> List[Dict]:
    """Read all runs in EXPERIMENT_NAME back out of MLflow.

    Used by `--analyze`: after running the actual trainings as separate
    subprocesses (which doesn't return Python dicts back to us), we
    rehydrate the same results dict shape by querying MLflow directly.
    """
    mlflow.set_tracking_uri(config.MLRUNS_DIR.as_uri())
    client = mlflow.MlflowClient()
    exp = client.get_experiment_by_name(EXPERIMENT_NAME)
    if exp is None:
        raise RuntimeError(
            f"MLflow experiment '{EXPERIMENT_NAME}' not found. "
            f"Did the sweep ever start?"
        )

    runs = client.search_runs(experiment_ids=[exp.experiment_id], max_results=200)
    results: List[Dict] = []

    for run in runs:
        params = run.data.params
        metrics = run.data.metrics
        run_id = run.info.run_id

        # Skip runs that died before logging final metrics — they would
        # otherwise show up as NaN rows and confuse the analysis.
        if "test_f1" not in metrics:
            continue

        # train_acc_at_best / val_acc_at_best aren't stored as a final
        # scalar — they're time-series metrics. Walk the history and pick
        # the value at step == best_epoch.
        best_epoch = int(metrics.get("best_epoch", 0))
        train_acc_at_best = float("nan")
        val_acc_at_best = float("nan")
        if best_epoch > 0:
            for h in client.get_metric_history(run_id, "train_acc"):
                if h.step == best_epoch:
                    train_acc_at_best = h.value
                    break
            for h in client.get_metric_history(run_id, "val_acc"):
                if h.step == best_epoch:
                    val_acc_at_best = h.value
                    break

        results.append({
            "model":             params.get("model", ""),
            "dropout":           float(params.get("dropout", 0)),
            "lr":                float(params.get("lr", 0)),
            "batch":             int(params.get("batch_size", 0)),
            "optimizer":         params.get("optimizer", ""),
            "best_val_loss":     metrics.get("best_val_loss", float("nan")),
            "best_epoch":        best_epoch,
            "train_acc_at_best": train_acc_at_best,
            "val_acc_at_best":   val_acc_at_best,
            "test_loss":         metrics.get("test_loss", float("nan")),
            "test_accuracy":     metrics.get("test_accuracy", float("nan")),
            "test_precision":    metrics.get("test_precision", float("nan")),
            "test_recall":       metrics.get("test_recall", float("nan")),
            "test_f1":           metrics.get("test_f1", float("nan")),
            "test_roc_auc":      metrics.get("test_roc_auc", float("nan")),
            "run_id":            run_id,
        })

    # Sort by (model, dropout) so the table reads cleanly
    results.sort(key=lambda r: (r["model"], r["dropout"]))
    return results


# ============================================================ reporting

def print_table(results: List[Dict]) -> None:
    """Print a fixed-width comparison table to stdout."""
    print("\n" + "=" * 96)
    print("DROPOUT SWEEP — results")
    print("=" * 96)
    print(f"{'model':<6}{'dropout':>8}{'best_ep':>9}"
          f"{'train_acc':>11}{'val_acc':>10}"
          f"{'test_acc':>10}{'precision':>11}{'recall':>9}"
          f"{'f1':>7}{'auc':>7}")
    print("-" * 96)

    ok = [r for r in results if "error" not in r]
    for r in sorted(ok, key=lambda r: (r["model"], r["dropout"])):
        print(
            f"{r['model']:<6}{r['dropout']:>8.2f}{r['best_epoch']:>9d}"
            f"{r['train_acc_at_best']:>11.3f}{r['val_acc_at_best']:>10.3f}"
            f"{r['test_accuracy']:>10.3f}{r['test_precision']:>11.3f}"
            f"{r['test_recall']:>9.3f}"
            f"{r['test_f1']:>7.3f}{r['test_roc_auc']:>7.3f}"
        )


def save_results_csv(results: List[Dict], path: Path) -> None:
    """Save the per-run results as CSV for the paper / further analysis."""
    if not results:
        return
    fieldnames = [
        "model", "dropout", "best_epoch",
        "train_acc_at_best", "val_acc_at_best",
        "test_accuracy", "test_precision", "test_recall",
        "test_f1", "test_roc_auc",
        "best_val_loss", "test_loss", "run_id",
        "lr", "batch", "optimizer",
    ]
    extra = {k for r in results for k in r if k not in fieldnames}
    fieldnames.extend(sorted(extra))

    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in results:
            w.writerow({k: r.get(k, "") for k in fieldnames})


# ============================================================ plots

def plot_analysis(results: List[Dict], save_path: Path) -> None:
    """2 x 2 panel summarizing the sweep."""
    ok = [r for r in results if "error" not in r]
    by_model = {m: sorted([r for r in ok if r["model"] == m],
                          key=lambda r: r["dropout"])
                for m in MODELS}

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    COLORS = {"mlp": "#E76F51", "cnn": "#2A9D8F"}
    MARKER = "o"

    def line(ax, ys_key, ylabel, title, ylim=None):
        for m in MODELS:
            rows = by_model[m]
            if not rows:
                continue
            xs = [r["dropout"] for r in rows]
            ys = [r[ys_key] for r in rows] if isinstance(ys_key, str) \
                 else [ys_key(r) for r in rows]
            ax.plot(xs, ys, marker=MARKER, linewidth=2,
                    color=COLORS[m], label=m.upper())
        ax.set_xlabel("Dropout rate  p")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        if ylim:
            ax.set_ylim(ylim)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="best")

    # Panel 1 — Val accuracy at the best epoch
    line(
        axes[0, 0], "val_acc_at_best",
        "Val accuracy at best epoch",
        "Validation accuracy vs dropout",
        ylim=(0, 1),
    )

    # Panel 2 — Test F1
    line(
        axes[0, 1], "test_f1",
        "Test F1",
        "Test-set F1 vs dropout (positive class = not_ok)",
        ylim=(0, 1),
    )

    # Panel 3 — Generalization gap = train_acc - val_acc (overfitting indicator)
    line(
        axes[1, 0],
        lambda r: r["train_acc_at_best"] - r["val_acc_at_best"],
        "train_acc  -  val_acc  (at best epoch)",
        "Generalization gap vs dropout",
    )
    axes[1, 0].axhline(y=0, color="gray", linestyle="--", alpha=0.5)

    # Panel 4 — Best epoch (does dropout extend or delay learning?)
    line(
        axes[1, 1], "best_epoch",
        "Best epoch (where val_loss was minimal)",
        "Training length vs dropout",
    )

    fig.suptitle(
        "Dropout sweep — Khan's hyperparameter experiment\n"
        "Held fixed: lr=1e-3 · batch=32 · optimizer=adam · seed=42 · "
        "augment=True · early-stop patience=5",
        fontsize=13, y=1.005,
    )
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


# ============================================================ entry

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Khan's dropout hyperparameter sweep.",
    )
    parser.add_argument(
        "--analyze", action="store_true",
        help=("Skip training and just rebuild the table + plot from "
              "MLflow runs already on disk under "
              f"experiment '{EXPERIMENT_NAME}'."),
    )
    args = parser.parse_args()

    out_dir = config.FIGURES_DIR / "dropout_sweep"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.analyze:
        print(f"Loading results from MLflow experiment '{EXPERIMENT_NAME}' ...")
        results = load_results_from_mlflow()
        print(f"  found {len(results)} runs.")
    else:
        print(f"Starting dropout sweep ({len(MODELS) * len(DROPOUT_VALUES)} "
              f"runs)\nExperiment: {EXPERIMENT_NAME}\n")
        results = sweep()

    print_table(results)
    save_results_csv(results, out_dir / "results.csv")
    plot_analysis(results, out_dir / "analysis.png")

    print(f"\nResults saved to:")
    print(f"  {out_dir / 'results.csv'}")
    print(f"  {out_dir / 'analysis.png'}")
    print(f"\nBrowse runs in MLflow UI under experiment: {EXPERIMENT_NAME}")


if __name__ == "__main__":
    main()
