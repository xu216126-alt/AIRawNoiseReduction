"""Tiny residual Bayer denoiser (model-v001). Prove trainability, not product IQ."""

from __future__ import annotations

from typing import Any

try:
    import torch
    from torch import nn
except ImportError as exc:  # pragma: no cover - exercised via CLI install hint
    raise ImportError(
        "未安装 torch。请运行: pip install -r ml-lab/requirements.txt"
    ) from exc

from training.constants import DEFAULT_DEPTH, DEFAULT_WIDTH, MODEL_VERSION
from training.pack import PACK_CHANNELS


class ResidualBlock(nn.Module):
    def __init__(self, width: int) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(width, width, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(width, width, kernel_size=3, padding=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = self.conv2(torch.relu(self.conv1(x)))
        return torch.relu(x + residual)


class TinyBayerResDenoiser(nn.Module):
    """4-ch packed RGGB residual net.

    Predicts noise; denoised = input - noise. First version is intentionally
    small so a MacBook Air M1 can finish a short epoch experiment.
    """

    def __init__(self, width: int = DEFAULT_WIDTH, depth: int = DEFAULT_DEPTH) -> None:
        super().__init__()
        if width < 4 or depth < 1:
            raise ValueError(f"width>=4 and depth>=1 required, got width={width} depth={depth}")
        self.width = width
        self.depth = depth
        self.head = nn.Conv2d(PACK_CHANNELS, width, kernel_size=3, padding=1)
        self.blocks = nn.Sequential(*[ResidualBlock(width) for _ in range(depth)])
        self.tail = nn.Conv2d(width, PACK_CHANNELS, kernel_size=3, padding=1)

    def forward(self, packed: torch.Tensor) -> torch.Tensor:
        if packed.ndim != 4 or packed.shape[1] != PACK_CHANNELS:
            raise ValueError(f"expected (N, 4, H, W), got {tuple(packed.shape)}")
        features = torch.relu(self.head(packed))
        features = self.blocks(features)
        noise = self.tail(features)
        return packed - noise


def build_model(width: int = DEFAULT_WIDTH, depth: int = DEFAULT_DEPTH) -> TinyBayerResDenoiser:
    return TinyBayerResDenoiser(width=width, depth=depth)


def model_config(width: int = DEFAULT_WIDTH, depth: int = DEFAULT_DEPTH) -> dict[str, Any]:
    return {
        "version": MODEL_VERSION,
        "architecture": "TinyBayerResDenoiser",
        "input": "packed_rggb_4ch",
        "output": "packed_rggb_4ch",
        "residual": "predict_noise_then_subtract",
        "width": width,
        "depth": depth,
        "in_channels": PACK_CHANNELS,
        "notes": "Bayer domain only. Demosaic is preview-only, not a training input.",
    }
