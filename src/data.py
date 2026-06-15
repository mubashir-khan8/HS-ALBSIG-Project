"""
data.py — Custom ok / not-ok labeling and DataLoader construction.

Per the project brief (slide 0-6) we do NOT use the MVTec original
train/test split, because the original train folder contains only good
samples. Instead:

    label "ok"     = train/good + test/good
    label "not_ok" = every other test/<defect>/ folder combined

We then split this unified pool into train / val / test using a
stratified 70/15/15 split with a fixed seed (config.SEED) so the class
balance is preserved across splits and the run is reproducible.

Augmentation policy: GEOMETRIC ONLY.
    Color jitter, hue/saturation shifts and RandomErasing are deliberately
    excluded because 'color', 'pill_type' and 'contamination' are themselves
    defect classes in this dataset — photometric augmentation would risk
    destroying the signal the network has to learn.

Contributors:
    - Khan: entire file (Step 4 deliverable)
"""

from __future__ import annotations
import random
from pathlib import Path
from typing import Tuple, List

import numpy as np
import torch
from PIL import Image
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

from . import config


IMG_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff"}


# --------------------------------------------------------------------- seed
def set_seed(seed: int) -> None:
    """Best-effort reproducibility across stdlib, NumPy and PyTorch."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():           # belt-and-braces; we're on CPU
        torch.cuda.manual_seed_all(seed)


# --------------------------------------------------------------------- collect
def _images_in(folder: Path) -> List[Path]:
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in IMG_EXTS
    )


def _collect_paths(data_dir: Path) -> Tuple[List[Path], List[int]]:
    """Walk `data_dir` and return (paths, labels) following the custom rule.

    Returns:
        paths:  list[Path], one per image
        labels: list[int],  using config.LABEL_TO_IDX values
    """
    paths: List[Path] = []
    labels: List[int] = []

    ok_idx = config.LABEL_TO_IDX["ok"]
    not_ok_idx = config.LABEL_TO_IDX["not_ok"]

    # --- "ok" : train/good + test/good
    for p in _images_in(data_dir / "train" / "good"):
        paths.append(p)
        labels.append(ok_idx)
    for p in _images_in(data_dir / "test" / "good"):
        paths.append(p)
        labels.append(ok_idx)

    # --- "not_ok" : every other test/<defect>/
    test_dir = data_dir / "test"
    for defect_dir in sorted(test_dir.iterdir()):
        if defect_dir.is_dir() and defect_dir.name != "good":
            for p in _images_in(defect_dir):
                paths.append(p)
                labels.append(not_ok_idx)

    return paths, labels


# --------------------------------------------------------------------- split
def _stratified_split(paths, labels):
    """Stratified 70/15/15 split using config.SEED.

    Implemented as two sklearn `train_test_split` calls:
        1.  70% train  vs  30% rest
        2.  50/50 split of `rest`  ->  15% val  +  15% test

    Returns a 6-tuple:
        p_train, y_train,
        p_val,   y_val,
        p_test,  y_test
    """
    rest_frac = config.VAL_FRAC + config.TEST_FRAC      # 0.30

    p_train, p_rest, y_train, y_rest = train_test_split(
        paths, labels,
        test_size=rest_frac,
        stratify=labels,
        random_state=config.SEED,
    )

    # within the 30% rest, val/test gets a 50/50 split (-> 15/15 of total)
    val_within_rest = config.VAL_FRAC / rest_frac       # 0.50
    p_val, p_test, y_val, y_test = train_test_split(
        p_rest, y_rest,
        test_size=1.0 - val_within_rest,
        stratify=y_rest,
        random_state=config.SEED,
    )

    return p_train, y_train, p_val, y_val, p_test, y_test


# --------------------------------------------------------------------- dataset
class PillDataset(Dataset):
    """Loads a single image + integer label and applies the given transform."""

    def __init__(self, paths: List[Path], labels: List[int], transform=None):
        if len(paths) != len(labels):
            raise ValueError("paths and labels must have the same length.")
        self.paths = paths
        self.labels = labels
        self.transform = transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx):
        # convert("RGB") handles the rare grayscale or palette-mode PNG
        img = Image.open(self.paths[idx]).convert("RGB")
        if self.transform is not None:
            img = self.transform(img)
        return img, self.labels[idx]


# --------------------------------------------------------------------- transforms
def _build_transforms(image_size: int, augment: bool):
    """Return (train_transform, eval_transform).

    Eval is deterministic: Resize -> ToTensor -> Normalize.
    Train adds geometric augmentation only — see module docstring.
    """
    eval_tfm = transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=config.NORM_MEAN, std=config.NORM_STD),
    ])

    if not augment:
        return eval_tfm, eval_tfm

    # Resize to slightly larger than target, then RandomCrop down to size.
    # The +16 margin gives the crop something to choose from.
    pad = 16
    train_tfm = transforms.Compose([
        transforms.Resize((image_size + pad, image_size + pad)),
        transforms.RandomCrop(image_size),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.5),
        transforms.RandomRotation(degrees=15),
        transforms.ToTensor(),
        transforms.Normalize(mean=config.NORM_MEAN, std=config.NORM_STD),
    ])
    return train_tfm, eval_tfm


# --------------------------------------------------------------------- public API
def get_dataloaders(
    image_size: int,
    batch_size: int = config.BATCH_SIZE_DEFAULT,
    augment: bool = True,
) -> Tuple[DataLoader, DataLoader, DataLoader]:
    """Return (train_loader, val_loader, test_loader).

    Args:
        image_size:  side length to resize images to (square).
        batch_size:  forwarded to DataLoader.
        augment:     if True, apply geometric augmentation to the train
                     split only. Val and test stay deterministic.
    """
    set_seed(config.SEED)

    paths, labels = _collect_paths(config.DATA_DIR)
    if not paths:
        raise RuntimeError(
            f"No images found under {config.DATA_DIR}. "
            "Did you place MVTec AD pill data there? (See README.md.)"
        )

    p_train, y_train, p_val, y_val, p_test, y_test = _stratified_split(paths, labels)
    train_tfm, eval_tfm = _build_transforms(image_size, augment)

    train_ds = PillDataset(p_train, y_train, transform=train_tfm)
    val_ds   = PillDataset(p_val,   y_val,   transform=eval_tfm)
    test_ds  = PillDataset(p_test,  y_test,  transform=eval_tfm)

    g = torch.Generator().manual_seed(config.SEED)
    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True,
        num_workers=config.NUM_WORKERS, generator=g, drop_last=False,
    )
    val_loader = DataLoader(
        val_ds, batch_size=batch_size, shuffle=False,
        num_workers=config.NUM_WORKERS, drop_last=False,
    )
    test_loader = DataLoader(
        test_ds, batch_size=batch_size, shuffle=False,
        num_workers=config.NUM_WORKERS, drop_last=False,
    )
    return train_loader, val_loader, test_loader


# --------------------------------------------------------------------- sanity
def _sanity_check():
    """Quick smoke test: print split sizes, class balance, batch shape."""
    print("Building DataLoaders @ image_size=128, batch_size=32, augment=True ...\n")
    train_loader, val_loader, test_loader = get_dataloaders(
        image_size=128, batch_size=32, augment=True,
    )

    print(f"{'split':<8}{'size':>6}{'ok':>6}{'not_ok':>8}{'defect%':>10}")
    print("-" * 40)
    for name, loader in [("train", train_loader),
                         ("val",   val_loader),
                         ("test",  test_loader)]:
        ys: List[int] = []
        for _, y in loader:
            ys.extend(y.tolist())
        n = len(ys)
        n_not = sum(1 for v in ys if v == config.LABEL_TO_IDX["not_ok"])
        n_ok = n - n_not
        print(f"{name:<8}{n:>6}{n_ok:>6}{n_not:>8}{n_not / n:>9.1%}")

    # one batch shape + value-range check
    x, y = next(iter(train_loader))
    print()
    print(f"First train batch tensor : shape={tuple(x.shape)}  dtype={x.dtype}")
    print(f"Pixel range after norm   : [{x.min():.3f}, {x.max():.3f}]  "
          f"(roughly -2 to +2 expected for ImageNet stats)")
    print(f"Labels in batch          : {y.tolist()}")


if __name__ == "__main__":
    _sanity_check()
