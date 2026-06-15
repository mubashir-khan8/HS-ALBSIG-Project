"""
evaluate.py — Metrics and diagnostic plots for the binary task.

For defect detection, raw accuracy is misleading because the classes
are imbalanced (Step 3 measured 32.5% positives).  This module
computes the full standard suite and produces every plot we will need
in the term paper:

    compute_metrics      accuracy, precision, recall, F1, ROC-AUC
    evaluate_model       runs the model over a loader, returns
                         (y_true, y_pred, y_proba_positive) arrays
    plot_confusion_matrix
    plot_roc_curve
    plot_training_curves    (per-epoch loss + accuracy, train vs val)
    plot_misclassifications (grid of wrong predictions on test set)

`train.py` calls these at the end of every run and logs the figures
as MLflow artifacts tagged to the run, so each saved run carries its
own complete picture.

Contributors:
    - Khan: entire file (Step 7 deliverable)
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, Tuple

import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from torch.utils.data import DataLoader

from . import config


POSITIVE_LABEL = config.LABEL_TO_IDX["not_ok"]   # = 1
LABEL_NAMES = [config.IDX_TO_LABEL[0], config.IDX_TO_LABEL[1]]  # ["ok", "not_ok"]


# ============================================================ inference

@torch.no_grad()
def evaluate_model(
    model: torch.nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Run `model` over `loader` in eval mode.

    Returns three NumPy arrays of equal length:
        y_true   integer labels (0 = ok, 1 = not_ok)
        y_pred   argmax predictions (0 / 1)
        y_proba  P(not_ok) — softmax probability of the positive class
                 (the right input to roc_auc_score and roc_curve)
    """
    model.eval()
    all_logits = []
    all_targets = []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        all_logits.append(model(x).cpu())
        all_targets.append(y)

    logits = torch.cat(all_logits)
    y_true = torch.cat(all_targets).numpy()
    y_proba = torch.softmax(logits, dim=1).numpy()[:, POSITIVE_LABEL]
    y_pred = logits.argmax(dim=1).numpy()
    return y_true, y_pred, y_proba


# ============================================================ metrics

def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray,
) -> Dict[str, float]:
    """Return {accuracy, precision, recall, f1, roc_auc}.

    `pos_label=POSITIVE_LABEL` ensures precision/recall/F1 are computed
    against the defect class — the one we actually care about catching.
    `roc_auc` is NaN when y_true is degenerate (single class only).
    """
    one_class = len(np.unique(y_true)) < 2
    return {
        "accuracy":  float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(
            y_true, y_pred, pos_label=POSITIVE_LABEL, zero_division=0,
        )),
        "recall":    float(recall_score(
            y_true, y_pred, pos_label=POSITIVE_LABEL, zero_division=0,
        )),
        "f1":        float(f1_score(
            y_true, y_pred, pos_label=POSITIVE_LABEL, zero_division=0,
        )),
        "roc_auc":   float("nan") if one_class
                     else float(roc_auc_score(y_true, y_proba)),
    }


# ============================================================ plots

def plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    save_path: Path,
    title: str = "",
) -> None:
    """2x2 confusion matrix annotated with counts + percentages."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    total = cm.sum() or 1

    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(cm, cmap="Blues")
    for i in range(2):
        for j in range(2):
            count = cm[i, j]
            pct = count / total
            text_color = "white" if count > total / 2 else "black"
            ax.text(j, i, f"{count}\n{pct:.1%}",
                    ha="center", va="center",
                    color=text_color, fontsize=14, fontweight="bold")

    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(LABEL_NAMES)
    ax.set_yticklabels(LABEL_NAMES)
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")
    ax.set_title(title or "Confusion matrix")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


def plot_roc_curve(
    y_true: np.ndarray,
    y_proba: np.ndarray,
    save_path: Path,
    title: str = "",
) -> None:
    """ROC curve with AUC in the legend and the random-chance diagonal."""
    if len(np.unique(y_true)) < 2:
        # Degenerate: cannot compute ROC with one class
        fig, ax = plt.subplots(figsize=(5, 5))
        ax.text(0.5, 0.5, "Only one class present —\nROC undefined",
                ha="center", va="center", fontsize=12)
        ax.axis("off")
        fig.savefig(save_path, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return

    fpr, tpr, _ = roc_curve(y_true, y_proba)
    auc = roc_auc_score(y_true, y_proba)

    fig, ax = plt.subplots(figsize=(5.5, 5))
    ax.plot(fpr, tpr, linewidth=2, label=f"ROC  (AUC = {auc:.3f})")
    ax.plot([0, 1], [0, 1], "--", color="gray", label="Random chance")
    ax.set_xlim([0, 1])
    ax.set_ylim([0, 1.02])
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title(title or "ROC curve")
    ax.legend(loc="lower right")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


def plot_training_curves(
    history: Dict,
    save_path: Path,
    title: str = "",
) -> None:
    """Two panels: loss vs epoch, accuracy vs epoch — train + val."""
    epochs = list(range(1, len(history["train_loss"]) + 1))

    fig, (ax_loss, ax_acc) = plt.subplots(1, 2, figsize=(12, 4.5))

    ax_loss.plot(epochs, history["train_loss"], label="train", linewidth=2)
    ax_loss.plot(epochs, history["val_loss"],   label="val",   linewidth=2)
    if history.get("best_epoch"):
        ax_loss.axvline(x=history["best_epoch"], color="red",
                        linestyle="--", alpha=0.5,
                        label=f"best (epoch {history['best_epoch']})")
    ax_loss.set_xlabel("Epoch")
    ax_loss.set_ylabel("Cross-entropy loss")
    ax_loss.set_title("Loss")
    ax_loss.legend()
    ax_loss.grid(True, alpha=0.3)

    ax_acc.plot(epochs, history["train_acc"], label="train", linewidth=2)
    ax_acc.plot(epochs, history["val_acc"],   label="val",   linewidth=2)
    if history.get("best_epoch"):
        ax_acc.axvline(x=history["best_epoch"], color="red",
                       linestyle="--", alpha=0.5)
    ax_acc.set_xlabel("Epoch")
    ax_acc.set_ylabel("Accuracy")
    ax_acc.set_title("Accuracy")
    ax_acc.set_ylim([0, 1.02])
    ax_acc.legend()
    ax_acc.grid(True, alpha=0.3)

    fig.suptitle(title or "Training curves", fontsize=13, y=1.02)
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


@torch.no_grad()
def plot_misclassifications(
    model: torch.nn.Module,
    loader: DataLoader,
    device: torch.device,
    save_path: Path,
    max_samples: int = 12,
    title: str = "",
) -> None:
    """Grid of mis-classified images with true vs predicted labels."""
    model.eval()
    wrong = []  # (img_tensor[C,H,W], true_idx, pred_idx, P(not_ok))

    for x, y in loader:
        x_dev = x.to(device, non_blocking=True)
        logits = model(x_dev)
        probs = torch.softmax(logits, dim=1)
        preds = logits.argmax(dim=1)
        for i in range(x.size(0)):
            if preds[i].item() != y[i].item():
                wrong.append((
                    x[i].cpu(),
                    int(y[i].item()),
                    int(preds[i].item()),
                    float(probs[i, POSITIVE_LABEL].item()),
                ))
                if len(wrong) >= max_samples:
                    break
        if len(wrong) >= max_samples:
            break

    if not wrong:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, "Perfect score on test set —\nno misclassifications.",
                ha="center", va="center", fontsize=14)
        ax.axis("off")
        fig.savefig(save_path, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return

    cols = 4
    rows = (len(wrong) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3, rows * 3))
    axes = np.atleast_2d(axes).flatten()

    mean = np.array(config.NORM_MEAN)
    std = np.array(config.NORM_STD)

    for ax in axes:
        ax.axis("off")

    for i, (img_t, true_idx, pred_idx, p_pos) in enumerate(wrong):
        # de-normalize for visualization
        img = img_t.permute(1, 2, 0).numpy() * std + mean
        img = np.clip(img, 0, 1)
        axes[i].imshow(img)
        axes[i].set_title(
            f"true = {LABEL_NAMES[true_idx]}\n"
            f"pred = {LABEL_NAMES[pred_idx]}   p(not_ok)={p_pos:.2f}",
            fontsize=9,
        )

    fig.suptitle(title or f"Misclassified test samples ({len(wrong)} shown)",
                 fontsize=12, y=1.0)
    fig.tight_layout()
    fig.savefig(save_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


# ============================================================ standalone smoke

def _smoke_check_on_latest() -> None:
    """Load the most recent saved model and produce metrics + plots.

    Useful after running train.py: confirms evaluate.py works against
    real weights, and produces a sample of the figures we'll save per run.
    """
    from .data import get_dataloaders
    from .models import build_model

    pt_files = sorted(
        config.MODELS_DIR.glob("*.pt"),
        key=lambda p: p.stat().st_mtime, reverse=True,
    )
    if not pt_files:
        raise SystemExit(
            "No saved weights in outputs/models/. Run `python -m src.train ...` first."
        )

    weights_path = pt_files[0]
    model_kind = "cnn" if weights_path.name.lower().startswith("cnn") else "mlp"
    image_size = (config.IMG_SIZE_CNN if model_kind == "cnn"
                  else config.IMG_SIZE_MLP)

    print(f"Loading {weights_path.name} ({model_kind.upper()}, "
          f"image_size={image_size}) ...")
    model = build_model(model_kind, image_size=image_size, dropout=0.0)
    model.load_state_dict(torch.load(weights_path, weights_only=True))

    _, _, test_loader = get_dataloaders(
        image_size=image_size, batch_size=32, augment=False,
    )
    device = torch.device("cpu")
    model.to(device)

    y_true, y_pred, y_proba = evaluate_model(model, test_loader, device)
    metrics = compute_metrics(y_true, y_pred, y_proba)

    print(f"\nTest-set metrics ({len(y_true)} samples):")
    for k, v in metrics.items():
        print(f"  {k:9s} = {v:.4f}")

    out = config.FIGURES_DIR / "evaluate_smoke"
    out.mkdir(parents=True, exist_ok=True)

    plot_confusion_matrix(
        y_true, y_pred, out / "confusion_matrix.png",
        title=f"{model_kind.upper()}  ·  test confusion matrix",
    )
    plot_roc_curve(
        y_true, y_proba, out / "roc_curve.png",
        title=f"{model_kind.upper()}  ·  test ROC curve",
    )
    plot_misclassifications(
        model, test_loader, device, out / "misclassifications.png",
        title=f"{model_kind.upper()}  ·  misclassified test samples",
    )
    print(f"\nFigures saved to {out}/")


if __name__ == "__main__":
    _smoke_check_on_latest()
