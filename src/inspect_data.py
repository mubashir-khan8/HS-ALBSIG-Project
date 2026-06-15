"""
inspect_data.py — Step 3 of the roadmap.

Counts images per folder, validates that the custom ok / not-ok split
rule from CLAUDE.md §2.3 maps cleanly to the on-disk folder structure,
samples a few images per class for a montage, and prints the original
image dimensions so we can defend our resize choice (IMG_SIZE_MLP /
IMG_SIZE_CNN in src/config.py) in the interview.

Run with:
    python -m src.inspect_data

Outputs:
    - stdout: per-folder counts, class balance, dominant image size
    - outputs/figures/data_overview.png: 4x6 grid of sample images

Contributors:
    - Khan: entire file (Step 3 deliverable)
"""

from __future__ import annotations
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image

from . import config


IMG_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff"}


def list_images(folder: Path) -> list[Path]:
    """Return sorted image paths directly under `folder`."""
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in IMG_EXTS
    )


def main() -> None:
    root = config.DATA_DIR
    if not root.exists():
        raise SystemExit(
            f"Dataset not found at {root}.\n"
            "Download MVTec AD (pill category) and extract it there."
        )

    # ---- per-folder counts --------------------------------------------------
    train_good = list_images(root / "train" / "good")
    test_dir = root / "test"
    test_subdirs = sorted(d for d in test_dir.iterdir() if d.is_dir())
    test_buckets = {d.name: list_images(d) for d in test_subdirs}

    bar = "=" * 64
    print(bar)
    print(f"MVTec AD — pill category   ({root})")
    print(bar)
    print("\nRaw folder counts:")
    print(f"  train/good                       : {len(train_good):4d}")
    for name, paths in test_buckets.items():
        marker = "  (becomes 'ok')" if name == "good" else "  (becomes 'not_ok')"
        print(f"  test/{name:<25}: {len(paths):4d}{marker}")

    # ---- custom split rule from CLAUDE.md §2.3 ------------------------------
    ok_paths = train_good + test_buckets.get("good", [])
    not_ok_paths = [
        p for name, lst in test_buckets.items()
        if name != "good"
        for p in lst
    ]
    total = len(ok_paths) + len(not_ok_paths)

    print("\nApplying the custom split rule (slide 0-6 of the brief):")
    print(f"  label 'ok'     (train/good + test/good)         : {len(ok_paths):4d}")
    print(f"  label 'not_ok' (all other test/* combined)      : {len(not_ok_paths):4d}")
    print(f"  total                                           : {total:4d}")
    if total:
        print(f"  positive-class share (not_ok / total)           : "
              f"{len(not_ok_paths) / total:.1%}")

    # ---- image-size sample --------------------------------------------------
    sizes: Counter[tuple[int, int]] = Counter()
    modes: Counter[str] = Counter()
    sample_for_size = (ok_paths[:50] + not_ok_paths[:50])
    for p in sample_for_size:
        with Image.open(p) as im:
            sizes[im.size] += 1
            modes[im.mode] += 1

    print("\nImage size (from a sample of 100):")
    for size, count in sizes.most_common(5):
        print(f"  {size[0]:4d} x {size[1]:4d}  -> {count} images")
    print(f"\nColor mode: {dict(modes)}")

    if sizes:
        dominant = sizes.most_common(1)[0][0]
        print(
            f"\nResize decision (already set in src/config.py):\n"
            f"  IMG_SIZE_MLP = {config.IMG_SIZE_MLP}"
            f"   -> {config.IMG_SIZE_MLP ** 2 * 3:>7d} input features per image\n"
            f"  IMG_SIZE_CNN = {config.IMG_SIZE_CNN}"
            f"   -> conv tensor {config.IMG_SIZE_CNN}x{config.IMG_SIZE_CNN}x3\n"
            f"  Originals are {dominant[0]}x{dominant[1]} px — "
            f"both choices are aggressive downsamples justified by the CPU budget."
        )

    # ---- montage ------------------------------------------------------------
    out_path = config.FIGURES_DIR / "data_overview.png"
    print(f"\nWriting montage to {out_path} ...")

    fig, axes = plt.subplots(4, 6, figsize=(15, 10))

    # top two rows: 12 ok samples (mix train/good and test/good)
    n_train_good = min(8, len(train_good))
    n_test_good = min(4, len(test_buckets.get("good", [])))
    ok_montage = train_good[:n_train_good] + test_buckets.get("good", [])[:n_test_good]
    for i, ax in enumerate(axes[:2].flatten()):
        if i < len(ok_montage):
            p = ok_montage[i]
            with Image.open(p) as im:
                ax.imshow(im)
            ax.set_title(f"ok\n{p.parent.name}/{p.name}", fontsize=7)
        ax.axis("off")

    # bottom two rows: defective samples, spread across all defect classes.
    # ceil(12/n_classes) per class so 7 classes → 2 each = 14, sliced to 12,
    # which fills the grid (no empty cells) while still hitting every class.
    import math
    not_ok_montage: list[tuple[str, Path]] = []
    defect_names = [n for n in test_buckets if n != "good"]
    per_class = math.ceil(12 / max(1, len(defect_names)))
    for name in defect_names:
        for p in test_buckets[name][:per_class]:
            not_ok_montage.append((name, p))
    not_ok_montage = not_ok_montage[:12]
    for i, ax in enumerate(axes[2:].flatten()):
        if i < len(not_ok_montage):
            name, p = not_ok_montage[i]
            with Image.open(p) as im:
                ax.imshow(im)
            ax.set_title(f"not_ok · {name}\n{p.name}", fontsize=7)
        ax.axis("off")

    fig.suptitle(
        f"MVTec AD — pill category  ·  "
        f"ok = {len(ok_paths)},  not_ok = {len(not_ok_paths)},  "
        f"defect classes = {len(defect_names)}",
        fontsize=12, y=0.995,
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {out_path}")

    # ---- sanity checks ------------------------------------------------------
    print("\nSanity checks:")
    print(f"  - train/good non-empty   : {'YES' if train_good else 'NO'}")
    print(f"  - test/good non-empty    : {'YES' if test_buckets.get('good') else 'NO'}")
    print(f"  - defect classes present : {len(defect_names)}")
    print(f"  - ground_truth folder ignored : "
          f"{'YES' if (root / 'ground_truth').exists() else 'N/A'}")
    print("\nIf all four say YES (or N/A), the split rule from CLAUDE.md §2.3")
    print("maps cleanly to your folder layout. Proceed to Step 4 (data.py).")


if __name__ == "__main__":
    main()
