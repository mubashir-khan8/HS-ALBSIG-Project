"""
sweep_batch.py — Harun Kazija's hyperparameter experiment.

Hyperparameter under study: mini-batch size.
Connects to the syllabus topics "Model learning" (gradient-noise level)
and "Overfitting and regularization" (small batches act as implicit
regularizers via gradient noise).

Methodology
-----------
Sweep batch in {8, 16, 32, 64, 128} on BOTH the MLP and the CNN.
Everything else is held fixed so batch is the only variable:
    dropout=0.0,  lr=1e-3,  optimizer=adam,  epochs=30,
    patience=5,  seed=42,  augment=True.

Each (model, batch) combination is logged as its own MLflow run in the
experiment "batch-sweep-Harun", tagged contributor=Harun.

Expected story:
    Very small batches (8): noisy gradient -> longer training, potentially
    better generalisation but slower wall-time.
    Mid batches (32-64): the usual default zone, smooth convergence.
    Large batches (128): smoother gradient, faster per-epoch but each
    step is less varied -> possibly worse generalisation.

Run with:
    python -m src.sweep_batch             # full sweep
    python -m src.sweep_batch --analyze   # rebuild table+plot from MLflow

Total wall time: ~40 min on CPU (10 runs).

Contributors:
    - Harun Kazija: entire file (the sweep design + analysis)
    - Khan: scaffolding mirrored from src/sweep_dropout.py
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

SWEEP_VALUES = (8, 16, 32, 64, 128)
MODELS = ("mlp", "cnn")
EXPERIMENT_NAME = "batch-sweep-Harun"
CONTRIBUTOR = "Harun"


def _build_args(model: str, batch: int) -> argparse.Namespace:
    return argparse.Namespace(
        model=model,
        image_size=None,
        epochs=30,
        batch=batch,                    # <-- swept
        patience=5,
        no_augment=False,
        lr=1e-3,
        dropout=0.0,
        optimizer="adam",
        seed=42,
        tag=CONTRIBUTOR,
        experiment=EXPERIMENT_NAME,
        run_name=f"{model}_bs{batch}",
    )


def sweep() -> List[Dict]:
    results: List[Dict] = []
    total = len(MODELS) * len(SWEEP_VALUES)
    counter = 0
    for model in MODELS:
        for bs in SWEEP_VALUES:
            counter += 1
            print("\n" + "=" * 72)
            print(f"[{counter}/{total}]  model={model.upper()}  batch={bs}")
            print("=" * 72 + "\n")
            try:
                results.append(run_training(_build_args(model, bs)))
            except Exception as e:                                # noqa: BLE001
                print(f"FAILED: {e!r}")
                results.append({"model": model, "batch": bs, "error": str(e)})
    return results


# ============================================================ reload from MLflow

def load_results_from_mlflow() -> List[Dict]:
    mlflow.set_tracking_uri(config.MLRUNS_DIR.as_uri())
    client = mlflow.MlflowClient()
    exp = client.get_experiment_by_name(EXPERIMENT_NAME)
    if exp is None:
        raise RuntimeError(f"Experiment '{EXPERIMENT_NAME}' not found.")

    results: List[Dict] = []
    for run in client.search_runs(experiment_ids=[exp.experiment_id],
                                  max_results=200):
        params, metrics = run.data.params, run.data.metrics
        if "test_f1" not in metrics:
            continue
        best_epoch = int(metrics.get("best_epoch", 0))
        train_acc = val_acc = float("nan")
        if best_epoch > 0:
            for h in client.get_metric_history(run.info.run_id, "train_acc"):
                if h.step == best_epoch:
                    train_acc = h.value
                    break
            for h in client.get_metric_history(run.info.run_id, "val_acc"):
                if h.step == best_epoch:
                    val_acc = h.value
                    break
        results.append({
            "model":             params.get("model", ""),
            "batch":             int(params.get("batch_size", 0)),   # NB: 'batch_size' is the param name
            "best_val_loss":     metrics.get("best_val_loss", float("nan")),
            "best_epoch":        best_epoch,
            "train_acc_at_best": train_acc,
            "val_acc_at_best":   val_acc,
            "test_loss":         metrics.get("test_loss", float("nan")),
            "test_accuracy":     metrics.get("test_accuracy", float("nan")),
            "test_precision":    metrics.get("test_precision", float("nan")),
            "test_recall":       metrics.get("test_recall", float("nan")),
            "test_f1":           metrics.get("test_f1", float("nan")),
            "test_roc_auc":      metrics.get("test_roc_auc", float("nan")),
            "run_id":            run.info.run_id,
        })
    results.sort(key=lambda r: (r["model"], r["batch"]))
    return results


# ============================================================ reporting

def print_table(results: List[Dict]) -> None:
    print("\n" + "=" * 96)
    print(f"BATCH SWEEP — results  (contributor: {CONTRIBUTOR})")
    print("=" * 96)
    print(f"{'model':<6}{'batch':>7}{'best_ep':>9}"
          f"{'train_acc':>11}{'val_acc':>10}"
          f"{'test_acc':>10}{'precision':>11}{'recall':>9}"
          f"{'f1':>7}{'auc':>7}")
    print("-" * 96)
    for r in sorted([r for r in results if "error" not in r],
                    key=lambda r: (r["model"], r["batch"])):
        print(
            f"{r['model']:<6}{r['batch']:>7d}{r['best_epoch']:>9d}"
            f"{r['train_acc_at_best']:>11.3f}{r['val_acc_at_best']:>10.3f}"
            f"{r['test_accuracy']:>10.3f}{r['test_precision']:>11.3f}"
            f"{r['test_recall']:>9.3f}"
            f"{r['test_f1']:>7.3f}{r['test_roc_auc']:>7.3f}"
        )


def save_results_csv(results: List[Dict], path: Path) -> None:
    if not results:
        return
    fields = [
        "model", "batch", "best_epoch", "train_acc_at_best", "val_acc_at_best",
        "test_accuracy", "test_precision", "test_recall",
        "test_f1", "test_roc_auc", "best_val_loss", "test_loss", "run_id",
    ]
    extra = {k for r in results for k in r if k not in fields}
    fields.extend(sorted(extra))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in results:
            w.writerow({k: r.get(k, "") for k in fields})


# ============================================================ plot

def plot_analysis(results: List[Dict], save_path: Path) -> None:
    ok = [r for r in results if "error" not in r]
    by_model = {m: sorted([r for r in ok if r["model"] == m],
                          key=lambda r: r["batch"]) for m in MODELS}
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    COL = {"mlp": "#E76F51", "cnn": "#2A9D8F"}

    def line(ax, key, ylabel, title, ylim=None):
        for m in MODELS:
            rows = by_model[m]
            if not rows:
                continue
            xs = [r["batch"] for r in rows]
            ys = ([r[key] for r in rows] if isinstance(key, str)
                  else [key(r) for r in rows])
            ax.plot(xs, ys, marker="o", linewidth=2, color=COL[m],
                    label=m.upper())
        ax.set_xscale("log", base=2)         # batch sizes are powers of 2
        ax.set_xticks(SWEEP_VALUES)
        ax.set_xticklabels([str(b) for b in SWEEP_VALUES])
        ax.set_xlabel("Batch size")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        if ylim:
            ax.set_ylim(ylim)
        ax.grid(True, alpha=0.3, which="both")
        ax.legend(loc="best")

    line(axes[0, 0], "val_acc_at_best",
         "Val accuracy at best epoch",
         "Validation accuracy vs batch size", ylim=(0, 1))
    line(axes[0, 1], "test_f1",
         "Test F1",
         "Test-set F1 vs batch size", ylim=(0, 1))
    line(axes[1, 0],
         lambda r: r["train_acc_at_best"] - r["val_acc_at_best"],
         "train_acc - val_acc",
         "Generalisation gap vs batch size")
    axes[1, 0].axhline(y=0, color="gray", linestyle="--", alpha=0.5)
    line(axes[1, 1], "best_epoch",
         "Best epoch",
         "Training length vs batch size")

    fig.suptitle(
        f"Batch-size sweep — {CONTRIBUTOR}'s hyperparameter experiment\n"
        "Held fixed: dropout=0.0 · lr=1e-3 · optimizer=adam · seed=42 · "
        "augment=True · early-stop patience=5",
        fontsize=13, y=1.005,
    )
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


# ============================================================ entry

def main() -> None:
    p = argparse.ArgumentParser(description=f"{CONTRIBUTOR}'s batch sweep.")
    p.add_argument("--analyze", action="store_true")
    args = p.parse_args()

    out_dir = config.FIGURES_DIR / "batch_sweep"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.analyze:
        print(f"Loading results from MLflow experiment '{EXPERIMENT_NAME}' ...")
        results = load_results_from_mlflow()
        print(f"  found {len(results)} runs.")
    else:
        print(f"Starting batch-size sweep ({len(MODELS) * len(SWEEP_VALUES)} runs)\n"
              f"Experiment: {EXPERIMENT_NAME}\n")
        results = sweep()

    print_table(results)
    save_results_csv(results, out_dir / "results.csv")
    plot_analysis(results, out_dir / "analysis.png")

    print(f"\nResults saved to:\n  {out_dir / 'results.csv'}\n  {out_dir / 'analysis.png'}")
    print(f"\nBrowse runs in MLflow UI under experiment: {EXPERIMENT_NAME}")


if __name__ == "__main__":
    main()
