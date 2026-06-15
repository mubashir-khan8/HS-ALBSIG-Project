"""
sweep_lr.py — Simelia Salvo's hyperparameter experiment.

Hyperparameter under study: learning rate.
Connects to the syllabus topic "Model learning -> loss & cost function"
and the standard "too low / good / too high / divergent" regimes.

Methodology
-----------
Sweep lr in {1e-5, 1e-4, 1e-3, 1e-2, 1e-1} on BOTH the MLP and the CNN.
Everything else is held fixed so lr is the only variable:
    dropout=0.0,  batch=32,  optimizer=adam,  epochs=30,
    patience=5,  seed=42,  augment=True.

Each (model, lr) combination is logged as its own MLflow run in the
experiment "lr-sweep-Simelia", tagged contributor=Simelia.

Expected story:
    Very low lr: model trains too slowly, never reaches a useful epoch
    before patience kicks in.
    Optimal lr: clean convergence + the best F1.
    Too high lr: loss oscillates or diverges; val accuracy drops.

Run with:
    python -m src.sweep_lr             # full sweep
    python -m src.sweep_lr --analyze   # rebuild table+plot from MLflow

Total wall time: ~40 min on CPU (10 runs).

Contributors:
    - Simelia Salvo: entire file (the sweep design + analysis)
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

SWEEP_VALUES = (1e-5, 1e-4, 1e-3, 1e-2, 1e-1)
MODELS = ("mlp", "cnn")
EXPERIMENT_NAME = "lr-sweep-Simelia"
CONTRIBUTOR = "Simelia"


def _build_args(model: str, lr: float) -> argparse.Namespace:
    return argparse.Namespace(
        model=model,
        image_size=None,
        epochs=30,
        batch=32,
        patience=5,
        no_augment=False,
        lr=lr,                          # <-- swept
        dropout=0.0,
        optimizer="adam",
        seed=42,
        tag=CONTRIBUTOR,
        experiment=EXPERIMENT_NAME,
        run_name=f"{model}_lr{lr:.0e}",
    )


def sweep() -> List[Dict]:
    results: List[Dict] = []
    total = len(MODELS) * len(SWEEP_VALUES)
    counter = 0
    for model in MODELS:
        for lr in SWEEP_VALUES:
            counter += 1
            print("\n" + "=" * 72)
            print(f"[{counter}/{total}]  model={model.upper()}  lr={lr:.0e}")
            print("=" * 72 + "\n")
            try:
                results.append(run_training(_build_args(model, lr)))
            except Exception as e:                                # noqa: BLE001
                print(f"FAILED: {e!r}")
                results.append({"model": model, "lr": lr, "error": str(e)})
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
            "lr":                float(params.get("lr", 0)),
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
    results.sort(key=lambda r: (r["model"], r["lr"]))
    return results


# ============================================================ reporting

def print_table(results: List[Dict]) -> None:
    print("\n" + "=" * 96)
    print(f"LR SWEEP — results  (contributor: {CONTRIBUTOR})")
    print("=" * 96)
    print(f"{'model':<6}{'lr':>10}{'best_ep':>9}"
          f"{'train_acc':>11}{'val_acc':>10}"
          f"{'test_acc':>10}{'precision':>11}{'recall':>9}"
          f"{'f1':>7}{'auc':>7}")
    print("-" * 96)
    for r in sorted([r for r in results if "error" not in r],
                    key=lambda r: (r["model"], r["lr"])):
        print(
            f"{r['model']:<6}{r['lr']:>10.0e}{r['best_epoch']:>9d}"
            f"{r['train_acc_at_best']:>11.3f}{r['val_acc_at_best']:>10.3f}"
            f"{r['test_accuracy']:>10.3f}{r['test_precision']:>11.3f}"
            f"{r['test_recall']:>9.3f}"
            f"{r['test_f1']:>7.3f}{r['test_roc_auc']:>7.3f}"
        )


def save_results_csv(results: List[Dict], path: Path) -> None:
    if not results:
        return
    fields = [
        "model", "lr", "best_epoch", "train_acc_at_best", "val_acc_at_best",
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
                          key=lambda r: r["lr"]) for m in MODELS}
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    COL = {"mlp": "#E76F51", "cnn": "#2A9D8F"}

    def line(ax, key, ylabel, title, ylim=None):
        for m in MODELS:
            rows = by_model[m]
            if not rows:
                continue
            xs = [r["lr"] for r in rows]
            ys = ([r[key] for r in rows] if isinstance(key, str)
                  else [key(r) for r in rows])
            ax.plot(xs, ys, marker="o", linewidth=2, color=COL[m],
                    label=m.upper())
        ax.set_xscale("log")               # lr is log-spaced
        ax.set_xlabel("Learning rate  (log scale)")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        if ylim:
            ax.set_ylim(ylim)
        ax.grid(True, alpha=0.3, which="both")
        ax.legend(loc="best")

    line(axes[0, 0], "val_acc_at_best",
         "Val accuracy at best epoch",
         "Validation accuracy vs learning rate", ylim=(0, 1))
    line(axes[0, 1], "test_f1",
         "Test F1",
         "Test-set F1 vs learning rate", ylim=(0, 1))
    line(axes[1, 0],
         lambda r: r["train_acc_at_best"] - r["val_acc_at_best"],
         "train_acc - val_acc",
         "Generalisation gap vs learning rate")
    axes[1, 0].axhline(y=0, color="gray", linestyle="--", alpha=0.5)
    line(axes[1, 1], "best_epoch",
         "Best epoch",
         "Training length vs learning rate")

    fig.suptitle(
        f"Learning-rate sweep — {CONTRIBUTOR}'s hyperparameter experiment\n"
        "Held fixed: dropout=0.0 · batch=32 · optimizer=adam · seed=42 · "
        "augment=True · early-stop patience=5",
        fontsize=13, y=1.005,
    )
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


# ============================================================ entry

def main() -> None:
    p = argparse.ArgumentParser(description=f"{CONTRIBUTOR}'s lr sweep.")
    p.add_argument("--analyze", action="store_true")
    args = p.parse_args()

    out_dir = config.FIGURES_DIR / "lr_sweep"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.analyze:
        print(f"Loading results from MLflow experiment '{EXPERIMENT_NAME}' ...")
        results = load_results_from_mlflow()
        print(f"  found {len(results)} runs.")
    else:
        print(f"Starting learning-rate sweep ({len(MODELS) * len(SWEEP_VALUES)} runs)\n"
              f"Experiment: {EXPERIMENT_NAME}\n")
        results = sweep()

    print_table(results)
    save_results_csv(results, out_dir / "results.csv")
    plot_analysis(results, out_dir / "analysis.png")

    print(f"\nResults saved to:\n  {out_dir / 'results.csv'}\n  {out_dir / 'analysis.png'}")
    print(f"\nBrowse runs in MLflow UI under experiment: {EXPERIMENT_NAME}")


if __name__ == "__main__":
    main()
