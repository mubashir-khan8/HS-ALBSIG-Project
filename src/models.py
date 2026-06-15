"""
models.py — MLP and CNN architectures for ok / not-ok pill classification.

Both architectures are intentionally modest because we train on CPU.
Every "shape" choice (depth, width, dropout placement) is parameterized
so we can sweep hyperparameters cleanly without rewriting the model.

Design note (matters for Khan's dropout sweep):
    Dropout layers are ALWAYS instantiated, even when dropout == 0.0.
    PyTorch's Dropout is a no-op at p=0, so the network topology stays
    identical across the entire sweep — only the regularization strength
    changes. That makes the sweep an apples-to-apples comparison.

Architectures at a glance
    MLP (image_size=64, 3 channels, ~6.4M params)
        Flatten(12288)
        -> Linear(12288 -> 512) -> ReLU -> Dropout
        -> Linear(512   -> 128) -> ReLU -> Dropout
        -> Linear(128   -> 2)

    SimpleCNN (image_size=128, 3 channels, ~585k params)
        [Conv 3x3 pad=1 -> BN -> ReLU -> MaxPool 2]  x4
            channel widths 16 -> 32 -> 64 -> 64
            spatial 128 -> 64 -> 32 -> 16 -> 8
        Flatten(64 * 8 * 8 = 4096)
        -> Linear(4096 -> 128) -> ReLU -> Dropout
        -> Linear(128  -> 2)

Contributors:
    - [TODO]: chose MLP hidden widths
    - [TODO]: chose CNN block layout
    - Khan: dropout placement; parameterization for the dropout sweep
"""

from __future__ import annotations
from typing import Tuple

import torch
import torch.nn as nn


# ============================================================ MLP

class MLP(nn.Module):
    """Flatten -> hidden FC layers -> output.

    Args:
        input_dim:    H * W * C of the resized image (default 64*64*3 = 12288)
        hidden_sizes: width of each hidden layer, e.g. (512, 128)
        dropout:      dropout probability applied after each hidden layer
                      (0.0 means the Dropout module is a no-op)
        num_classes:  2 for our binary task
    """

    def __init__(
        self,
        input_dim: int,
        hidden_sizes: Tuple[int, ...] = (512, 128),
        dropout: float = 0.0,
        num_classes: int = 2,
    ):
        super().__init__()
        layers: list[nn.Module] = [nn.Flatten()]
        prev = input_dim
        for h in hidden_sizes:
            layers.append(nn.Linear(prev, h))
            layers.append(nn.ReLU(inplace=True))
            layers.append(nn.Dropout(p=dropout))   # always present
            prev = h
        layers.append(nn.Linear(prev, num_classes))
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


# ============================================================ CNN

class SimpleCNN(nn.Module):
    """Stack of Conv-BN-ReLU-MaxPool blocks + a small FC head.

    Args:
        image_size:    side length of the (square) input image
        in_channels:   3 for RGB
        conv_channels: out-channels of each conv block, e.g. (16, 32, 64, 64)
                       — also the depth of the feature extractor
        fc_hidden:     width of the fully-connected head
        dropout:       dropout probability inside the FC head
        num_classes:   2 for our binary task
    """

    def __init__(
        self,
        image_size: int,
        in_channels: int = 3,
        conv_channels: Tuple[int, ...] = (16, 32, 64, 64),
        fc_hidden: int = 128,
        dropout: float = 0.0,
        num_classes: int = 2,
    ):
        super().__init__()

        if image_size % (2 ** len(conv_channels)) != 0:
            raise ValueError(
                f"image_size ({image_size}) must be divisible by "
                f"2^len(conv_channels) = {2 ** len(conv_channels)}"
            )

        # ---- feature extractor: Conv -> BN -> ReLU -> MaxPool, repeated ----
        feat: list[nn.Module] = []
        prev_c = in_channels
        for c in conv_channels:
            feat.append(nn.Conv2d(prev_c, c, kernel_size=3, padding=1, bias=False))
            feat.append(nn.BatchNorm2d(c))
            feat.append(nn.ReLU(inplace=True))
            feat.append(nn.MaxPool2d(kernel_size=2))
            prev_c = c
        self.features = nn.Sequential(*feat)

        # spatial size halves once per MaxPool(2) — compute the flattened dim
        spatial = image_size // (2 ** len(conv_channels))
        feat_dim = prev_c * spatial * spatial

        # ---- classifier head -------------------------------------------------
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(feat_dim, fc_hidden),
            nn.ReLU(inplace=True),
            nn.Dropout(p=dropout),                 # always present
            nn.Linear(fc_hidden, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


# ============================================================ factory + utils

def build_model(name: str, image_size: int, dropout: float = 0.0) -> nn.Module:
    """Factory used by train.py and sweep_dropout.py.

    Args:
        name:       "mlp" or "cnn"
        image_size: side length of the square input image
        dropout:    dropout probability (0.0 .. 1.0)
    """
    key = name.strip().lower()
    if key == "mlp":
        return MLP(input_dim=image_size * image_size * 3, dropout=dropout)
    if key == "cnn":
        return SimpleCNN(image_size=image_size, dropout=dropout)
    raise ValueError(f"Unknown model name: {name!r}. Use 'mlp' or 'cnn'.")


def count_parameters(model: nn.Module) -> int:
    """Total trainable parameters."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# ============================================================ sanity

def _sanity_check() -> None:
    """Build each model, forward a fake batch, report output shape + params."""
    cases = [
        ("mlp",  64,  3),
        ("cnn",  128, 3),
    ]
    for name, size, channels in cases:
        print(f"--- {name.upper()}  image_size={size}  dropout=0.3 ---")
        model = build_model(name, image_size=size, dropout=0.3)
        x = torch.randn(2, channels, size, size)
        y = model(x)
        n_params = count_parameters(model)
        print(f"  input  shape : {tuple(x.shape)}")
        print(f"  output shape : {tuple(y.shape)}")
        print(f"  parameters   : {n_params:>10,}")
        # Verify that dropout=0 produces deterministic output (no-op behaviour)
        model_eval = build_model(name, image_size=size, dropout=0.0).eval()
        torch.manual_seed(0)
        y1 = model_eval(x)
        torch.manual_seed(0)
        y2 = model_eval(x)
        assert torch.allclose(y1, y2), "Expected deterministic forward in eval mode."
        print(f"  determinism  : OK (eval-mode forward is reproducible)")
        print()


if __name__ == "__main__":
    _sanity_check()
