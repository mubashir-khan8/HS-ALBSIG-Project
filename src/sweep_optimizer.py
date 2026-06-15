"""
sweep_optimizer.py — Rayhanul Kabir's hyperparameter experiment.

Hyperparameter under study: optimizer choice (SGD vs Adam vs AdamW).
Connects to the syllabus topic "Model learning -> loss & cost function":
different optimisers traverse the same loss surface in different ways
(plain SGD momentum, Adam's adaptive per-parameter step, AdamW's
decoupled weight decay) and produce measurably different generalisation.

Methodology
-----------
Sweep optimizer in {sgd, adam, adamw} on BOTH the MLP and the CNN.
Everything else is held fixed so optimizer is the only variable:
    dropout=0.0,  lr=1e-3,  batch=32,  epochs=30,
    patience=5,  seed=42,  augment=True.

Each (model, optimizer) combination is logged as its own MLflow run
in the experiment "optimizer-sweep-Rayhanul", tagged
contributor=Rayhanul.

Expected story:
    SGD (with momentum=0.9): often slower to converge at small lr but
    sometimes generalises better.
    Adam: fastest convergence, the de-facto default.
    AdamW: like Adam but with properly decoupled weight decay — usually
    matches or beats Adam on small datasets.

Note: each optimizer has its own optimal learning rate.  This sweep
holds lr=1e-3 fixed so the comparison is apples-to-apples under the
team default; a joint (lr, optimizer) sweep would be a follow-up.

Run with:
    python -m src.sweep_optimizer             # full sweep
    python -m src.sweep_optimizer --analyze   # rebuild table+plot from MLflow

Total wall time: ~25 min on CPU (6 runs).

Contributors:
    - Rayhanul Kabir: entire file (the sweep design + analysis)
    - Khan: scaffolding mirrored from src/sweep_dropout.py
"""

from __future__ import annotations
import argparse
import csv
from pathlib import Path
from typing import Dict, List

import matplotlib.pyplot as plt
import numpy as np
import mlflow

from . import config
from .train import run_training


# ============================================================ sweep design

SWEEP_VALUES = ("sgd", "adam", "adamw")
MODELS = ("mlp", "cnn")
EXPERIMENT_NAME = "optimizer-sweep-Rayhanul"
CONTRIBUTOR = "Rayhanul"


def _build_args(model: str, optimizer: str) -> argparse.Namespace:
    return argparse.Namespace(
        model=model,
        image_size=None,
        epochs=30,
        batch=32,
        patience=5,
        no_augment=False,
        lr=1e-3,
        dropout=0.0,
        optimizer=optimizer,            # <-- swept
        seed=42,
        tag=CONTRIBUTOR,
        experiment=EXPERIMENT_NAME,
        run_name=f"{model}_{optimizer}",
    )


def sweep() -> List[Dict]:
    results: List[Dict] = []
    total = len(MODELS) * len(SWEEP_VALUES)
    counter = 0
    for model in MODELS:
        for opt in SWEEP_VALUES:
            counter += 1
            print("\n" + "=" * 72)
            print(f"[{counter}/{total}]  model={model.upper()}  optimizer={opt}")
            print("=" * 72 + "\n")
            try:
                results.append(run_training(_build_args(model, opt)))
            except Exception as e:                                # noqa: BLE001
                print(f"FAILED: {e!r}")
                results.append({"model": model, "optimizer": opt, "error": str(e)})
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
            "optimizer":         params.get("optimizer", ""),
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
    # sort by (model, then by the order in SWEEP_VALUES)
    order = {v: i for i, v in enumerate(SWEEP_VALUES)}
    results.sort(key=lambda r: (r["model"], order.get(r["optimizer"], 99)))
    return results


# ============================================================ reporting

def print_table(results: List[Dict]) -> None:
    print("\n" + "=" * 96)
    print(f"OPTIMIZER SWEEP — results  (contributor: {CONTRIBUTOR})")
    print("=" * 96)
    print(f"{'model':<6}{'optimizer':>10}{'best_ep':>9}"
          f"{'train_acc':>11}{'val_acc':>10}"
          f"{'test_acc':>10}{'precision':>11}{'recall':>9}"
          f"{'f1':>7}{'auc':>7}")
    print("-" * 96)
    order = {v: i for i, v in enumerate(SWEEP_VALUES)}
    for r in sorted([r for r in results if "error" not in r],
                    key=lambda r: (r["model"], order.get(r["optimizer"], 99))):
        print(
            f"{r['model']:<6}{r['optimizer']:>10}{r['best_epoch']:>9d}"
            f"{r['train_acc_at_best']:>11.3f}{r['val_acc_at_best']:>10.3f}"
            f"{r['test_accuracy']:>10.3f}{r['test_precision']:>11.3f}"
            f"{r['test_recall']:>9.3f}"
            f"{r['test_f1']:>7.3f}{r['test_roc_auc']:>7.3f}"
        )


def save_results_csv(results: List[Dict], path: Path) -> None:
    if not results:
        return
    fields = [
        "model", "optimizer", "best_epoch",
        "train_acc_at_best", "val_acc_at_best",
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
    """Grouped bar chart — categorical x-axis (optimizers)."""
    ok = [r for r in results if "error" not in r]
    by_model: Dict[str, Dict[str, Dict]] = {m: {} for m in MODELS}
    for r in ok:
        by_model[r["model"]][r["optimizer"]] = r

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    COL = {"mlp": "#E76F51", "cnn": "#2A9D8F"}

    def bar(ax, key, ylabel, title, ylim=None):
        x = np.arange(len(SWEEP_VALUES))
        width = 0.38
        for i, m in enumerate(MODELS):
            ys = []
            for opt in SWEEP_VALUES:
                row = by_model[m].get(opt)
                if row is None:
                    ys.append(float("nan"))
                else:
                    ys.append(key(row) if callable(key) else row[key])
            offset = -width / 2 + i * width
            ax.bar(x + offset, ys, width, color=COL[m], label=m.upper())
        ax.set_xticks(x)
        ax.set_xticklabels([v.upper() for v in SWEEP_VALUES])
        ax.set_xlabel("Optimizer")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        if ylim:
            ax.set_ylim(ylim)
        ax.grid(True, alpha=0.3, axis="y")
        ax.legend(loc="best")

    bar(axes[0, 0], "val_acc_at_best",
        "Val accuracy at best epoch",
        "Validation accuracy by optimizer", ylim=(0, 1))
    bar(axes[0, 1], "test_f1",
        "Test F1",
        "Test-set F1 by optimizer", ylim=(0, 1))
    bar(axes[1, 0],
        lambda r: r["train_acc_at_best"] - r["val_acc_at_best"],
        "train_acc - val_acc",
        "Generalisation gap by optimizer")
    axes[1, 0].axhline(y=0, color="gray", linestyle="--", alpha=0.5)
    bar(axes[1, 1], "best_epoch",
        "Best epoch",
        "Training length by optimizer")

    fig.suptitle(
        f"Optimizer sweep — {CONTRIBUTOR}'s hyperparameter experiment\n"
        "Held fixed: dropout=0.0 · lr=1e-3 · batch=32 · seed=42 · "
        "augment=True · early-stop patience=5",
        fontsize=13, y=1.005,
    )
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


# ============================================================ entry

def main() -> None:
    p = argparse.ArgumentParser(description=f"{CONTRIBUTOR}'s optimizer sweep.")
    p.add_argument("--analyze", action="store_true")
    args = p.parse_args()

    out_dir = config.FIGURES_DIR / "optimizer_sweep"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.analyze:
        print(f"Loading results from MLflow experiment '{EXPERIMENT_NAME}' ...")
        results = load_results_from_mlflow()
        print(f"  found {len(results)} runs.")
    else:
        print(f"Starting optimizer sweep ({len(MODELS) * len(SWEEP_VALUES)} runs)\n"
              f"Experiment: {EXPERIMENT_NAME}\n")
        results = sweep()

    print_table(results)
    save_results_csv(results, out_dir / "results.csv")
    plot_analysis(results, out_dir / "analysis.png")

    print(f"\nResults saved to:\n  {out_dir / 'results.csv'}\n  {out_dir / 'analysis.png'}")
    print(f"\nBrowse runs in MLflow UI under experiment: {EXPERIMENT_NAME}")


if __name__ == "__main__":
    main()
