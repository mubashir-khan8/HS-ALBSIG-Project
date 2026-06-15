"""
train.py — Training loop with MLflow tracking.

One script, every teammate's sweep. Every hyperparameter the team has
been assigned is a CLI flag (--lr, --batch, --optimizer, --dropout), so
the four sweeps in Phases C and "Step 12 helpers" all call this same
file with different arguments and stay directly comparable.

Usage (from project root, .venv activated):
    python -m src.train --model cnn --epochs 30 --lr 1e-3 --dropout 0.0 --tag Khan
    python -m src.train --model mlp --epochs 30 --lr 1e-3 --dropout 0.0 --tag Khan

Inspect runs in the MLflow UI:
    mlflow ui --backend-store-uri file:./mlruns
    # then open http://localhost:5000

What gets logged (per CLAUDE.md §2.8):
    Params    model, image_size, batch_size, lr, optimizer, dropout,
              seed, augment, epochs_max, patience,
              n_train / n_val / n_test, total_params
    Metrics   train_loss, train_acc, val_loss, val_acc per epoch;
              best_val_loss, best_epoch, test_loss, test_acc at the end
    Artifacts best-epoch model weights (.pt)
    Tags      contributor = <--tag value>  (so individual work is traceable)

NOTE on full metric suite (precision, recall, F1, ROC-AUC, confusion
matrix, ROC curve, training-curves plot): those will be added in Step 7
when evaluate.py exists. This file deliberately keeps the training loop
simple and lets evaluate.py own the metric/plot logic.

Contributors:
    - Khan: entire file (Step 6 deliverable)
"""

from __future__ import annotations
import argparse
from datetime import datetime
from typing import Tuple

import mlflow
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from . import config
from .data import get_dataloaders, set_seed
from .models import build_model, count_parameters
from .evaluate import (
    compute_metrics,
    evaluate_model,
    plot_confusion_matrix,
    plot_misclassifications,
    plot_roc_curve,
    plot_training_curves,
)


# ============================================================ helpers

def build_optimizer(name: str, params, lr: float) -> torch.optim.Optimizer:
    """Optimizer factory.  Centralised so Rayhanul's sweep is a CLI swap."""
    key = name.strip().lower()
    if key == "sgd":
        return torch.optim.SGD(params, lr=lr, momentum=0.9)
    if key == "adam":
        return torch.optim.Adam(params, lr=lr)
    if key == "adamw":
        return torch.optim.AdamW(params, lr=lr)
    raise ValueError(f"Unknown optimizer: {name!r}. Use sgd, adam or adamw.")


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    loss_fn: nn.Module,
    device: torch.device,
) -> Tuple[float, float]:
    """One pass over `loader` in train mode.  Returns (avg_loss, accuracy)."""
    model.train()
    total_loss = 0.0
    total_correct = 0
    total_samples = 0
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)

        optimizer.zero_grad()
        logits = model(x)
        loss = loss_fn(logits, y)
        loss.backward()
        optimizer.step()

        bs = x.size(0)
        total_loss += loss.item() * bs
        total_correct += (logits.argmax(dim=1) == y).sum().item()
        total_samples += bs

    return total_loss / total_samples, total_correct / total_samples


@torch.no_grad()
def evaluate_epoch(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    device: torch.device,
) -> Tuple[float, float]:
    """One pass over `loader` in eval mode (no grad).  Returns (avg_loss, accuracy)."""
    model.eval()
    total_loss = 0.0
    total_correct = 0
    total_samples = 0
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)

        logits = model(x)
        loss = loss_fn(logits, y)

        bs = x.size(0)
        total_loss += loss.item() * bs
        total_correct += (logits.argmax(dim=1) == y).sum().item()
        total_samples += bs

    return total_loss / total_samples, total_correct / total_samples


# ============================================================ main routine

def run_training(args: argparse.Namespace) -> dict:
    """End-to-end training: build, train with early stopping, log to MLflow.

    Returns a results dict with the headline metrics + MLflow run_id,
    so callers like sweep_dropout.py can aggregate across runs.
    """

    # ---- 1. setup ----------------------------------------------------------
    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    # Default image size depends on which model we're training
    if args.image_size is None:
        args.image_size = (
            config.IMG_SIZE_MLP if args.model == "mlp"
            else config.IMG_SIZE_CNN
        )

    augment = not args.no_augment

    # ---- 2. data + model + optimizer + loss --------------------------------
    train_loader, val_loader, test_loader = get_dataloaders(
        image_size=args.image_size, batch_size=args.batch, augment=augment,
    )
    model = build_model(args.model, image_size=args.image_size,
                        dropout=args.dropout).to(device)
    optimizer = build_optimizer(args.optimizer, model.parameters(), args.lr)
    loss_fn = nn.CrossEntropyLoss()

    n_params = count_parameters(model)
    print(f"Model: {args.model}  image_size={args.image_size}  "
          f"dropout={args.dropout}  params={n_params:,}")
    print(f"Train/Val/Test sizes: {len(train_loader.dataset)} / "
          f"{len(val_loader.dataset)} / {len(test_loader.dataset)}")

    # ---- 3. MLflow setup ---------------------------------------------------
    config.MLRUNS_DIR.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(config.MLRUNS_DIR.as_uri())

    experiment_name = args.experiment or f"{args.model}-baseline"
    mlflow.set_experiment(experiment_name)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_name = args.run_name or (
        f"{args.model}_lr{args.lr}_drop{args.dropout}_"
        f"bs{args.batch}_{args.optimizer}_{timestamp}"
    )

    print(f"MLflow experiment: {experiment_name}")
    print(f"MLflow run name  : {run_name}\n")

    with mlflow.start_run(run_name=run_name):
        mlflow.log_params({
            "model":        args.model,
            "image_size":   args.image_size,
            "batch_size":   args.batch,
            "lr":           args.lr,
            "dropout":      args.dropout,
            "optimizer":    args.optimizer,
            "seed":         args.seed,
            "augment":      augment,
            "epochs_max":   args.epochs,
            "patience":     args.patience,
            "n_train":      len(train_loader.dataset),
            "n_val":        len(val_loader.dataset),
            "n_test":       len(test_loader.dataset),
            "total_params": n_params,
        })
        if args.tag:
            mlflow.set_tag("contributor", args.tag)

        # ---- 4. training loop with early stopping --------------------------
        best_val_loss = float("inf")
        best_epoch = 0
        patience_counter = 0
        best_state: dict | None = None
        history: dict = {
            "train_loss": [], "train_acc": [],
            "val_loss":   [], "val_acc":   [],
        }

        for epoch in range(1, args.epochs + 1):
            train_loss, train_acc = train_one_epoch(
                model, train_loader, optimizer, loss_fn, device,
            )
            val_loss, val_acc = evaluate_epoch(
                model, val_loader, loss_fn, device,
            )

            mlflow.log_metrics({
                "train_loss": train_loss,
                "train_acc":  train_acc,
                "val_loss":   val_loss,
                "val_acc":    val_acc,
            }, step=epoch)
            history["train_loss"].append(train_loss)
            history["train_acc"].append(train_acc)
            history["val_loss"].append(val_loss)
            history["val_acc"].append(val_acc)

            improved = val_loss < best_val_loss
            mark = " *best" if improved else ""
            print(f"Epoch {epoch:3d}/{args.epochs}  "
                  f"train_loss={train_loss:.4f} train_acc={train_acc:.3f}  "
                  f"val_loss={val_loss:.4f} val_acc={val_acc:.3f}{mark}")

            if improved:
                best_val_loss = val_loss
                best_epoch = epoch
                # detach + cpu + clone so we hold a real snapshot
                best_state = {
                    k: v.detach().cpu().clone()
                    for k, v in model.state_dict().items()
                }
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= args.patience:
                    print(f"\nEarly stopping triggered at epoch {epoch} "
                          f"(best val_loss = {best_val_loss:.4f} "
                          f"at epoch {best_epoch}).")
                    break

        # ---- 5. restore best weights + full test evaluation -----------------
        if best_state is not None:
            model.load_state_dict(best_state)
        history["best_epoch"] = best_epoch

        # Test loss (cross-entropy, on the same scale as val_loss)
        test_loss, _ = evaluate_epoch(
            model, test_loader, loss_fn, device,
        )
        # Full metric suite (accuracy, precision, recall, F1, ROC-AUC)
        y_true, y_pred, y_proba = evaluate_model(model, test_loader, device)
        test_metrics = compute_metrics(y_true, y_pred, y_proba)

        print(f"\nTest-set metrics ({len(y_true)} samples):")
        print(f"  loss      = {test_loss:.4f}")
        for k, v in test_metrics.items():
            print(f"  {k:9s} = {v:.4f}")

        mlflow.log_metrics({
            "best_val_loss":  best_val_loss,
            "best_epoch":     best_epoch,
            "test_loss":      test_loss,
            "test_accuracy":  test_metrics["accuracy"],
            "test_precision": test_metrics["precision"],
            "test_recall":    test_metrics["recall"],
            "test_f1":        test_metrics["f1"],
            "test_roc_auc":   test_metrics["roc_auc"],
        })

        # ---- 6. plots: per-run folder + log each as an MLflow artifact ------
        fig_dir = config.FIGURES_DIR / run_name
        fig_dir.mkdir(parents=True, exist_ok=True)
        title_prefix = (
            f"{args.model.upper()}  ·  dropout={args.dropout}  ·  lr={args.lr}"
        )
        plot_confusion_matrix(
            y_true, y_pred, fig_dir / "confusion_matrix.png",
            title=f"{title_prefix}\nConfusion matrix",
        )
        plot_roc_curve(
            y_true, y_proba, fig_dir / "roc_curve.png",
            title=f"{title_prefix}\nROC curve",
        )
        plot_training_curves(
            history, fig_dir / "training_curves.png",
            title=f"{title_prefix}\nTraining curves",
        )
        plot_misclassifications(
            model, test_loader, device, fig_dir / "misclassifications.png",
            title=f"{title_prefix}\nMisclassified test samples",
        )
        for fig_path in sorted(fig_dir.glob("*.png")):
            mlflow.log_artifact(str(fig_path))

        # ---- 7. save weights + log artifact ---------------------------------
        weights_path = config.MODELS_DIR / f"{run_name}.pt"
        torch.save(best_state if best_state is not None else model.state_dict(),
                   weights_path)
        mlflow.log_artifact(str(weights_path))

        run_id = mlflow.active_run().info.run_id
        print(f"\nSaved weights to {weights_path}")
        print(f"MLflow run ID  : {run_id}")
        print(f"Inspect in UI  : mlflow ui --backend-store-uri "
              f"{config.MLRUNS_DIR.as_uri()}")

        # Return a results dict for programmatic callers (sweep_dropout.py).
        idx = max(0, best_epoch - 1)
        return {
            "model":             args.model,
            "dropout":           args.dropout,
            "lr":                args.lr,
            "batch":             args.batch,
            "optimizer":         args.optimizer,
            "best_val_loss":     best_val_loss,
            "best_epoch":        best_epoch,
            "train_acc_at_best": (history["train_acc"][idx]
                                  if history["train_acc"] else float("nan")),
            "val_acc_at_best":   (history["val_acc"][idx]
                                  if history["val_acc"] else float("nan")),
            "test_loss":         test_loss,
            "test_accuracy":     test_metrics["accuracy"],
            "test_precision":    test_metrics["precision"],
            "test_recall":       test_metrics["recall"],
            "test_f1":           test_metrics["f1"],
            "test_roc_auc":      test_metrics["roc_auc"],
            "run_id":            run_id,
        }


# ============================================================ CLI

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Train MLP or CNN on MVTec AD pill (Team 13).",
    )
    # required
    p.add_argument("--model", choices=["mlp", "cnn"], required=True,
                   help="Architecture to train.")
    # data / loop
    p.add_argument("--image-size", type=int, default=None,
                   help="Square side length. Defaults to config.IMG_SIZE_MLP "
                        "or IMG_SIZE_CNN.")
    p.add_argument("--epochs",  type=int,   default=30)
    p.add_argument("--batch",   type=int,   default=32, help="Batch size.")
    p.add_argument("--patience", type=int,  default=5,
                   help="Early-stop patience on val_loss (epochs).")
    p.add_argument("--no-augment", action="store_true",
                   help="Disable train-time augmentation.")
    # the four swept hyperparameters
    p.add_argument("--lr",        type=float, default=1e-3)
    p.add_argument("--dropout",   type=float, default=0.0)
    p.add_argument("--optimizer", default="adam",
                   choices=["sgd", "adam", "adamw"])
    # reproducibility
    p.add_argument("--seed", type=int, default=42)
    # MLflow tags / naming
    p.add_argument("--tag", type=str, default="",
                   help="MLflow contributor tag, e.g. 'Khan' for traceability.")
    p.add_argument("--experiment", type=str, default="",
                   help="MLflow experiment name. Defaults to '<model>-baseline'.")
    p.add_argument("--run-name", type=str, default="",
                   help="MLflow run name. Defaults to a descriptive string.")
    return p.parse_args()


if __name__ == "__main__":
    run_training(_parse_args())
