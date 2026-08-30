"""Bayer-domain helpers. Do not demosaic before using as RAW input."""

from __future__ import annotations

from typing import Any, Iterator

import numpy as np


def even_trim(arr: np.ndarray) -> np.ndarray:
    """Drop a trailing odd row/col so RGGB phase stays intact."""
    height, width = arr.shape[:2]
    return arr[: height - (height % 2), : width - (width % 2)]


def black_as_float(black_level: Any) -> float:
    if black_level is None:
        return 0.0
    if isinstance(black_level, (list, tuple)):
        values = [float(x) for x in black_level]
        return float(sum(values) / len(values)) if values else 0.0
    return float(black_level)


def to_linear(bayer: np.ndarray, black_level: Any, white_level: Any) -> np.ndarray:
    """Black-subtract and scale visible Bayer to float32 [0, 1]."""
    black = black_as_float(black_level)
    white = float(white_level) if white_level is not None else 1.0
    scale = white - black
    if scale <= 1e-6:
        raise ValueError(f"invalid black/white levels: black={black} white={white}")
    linear = even_trim(np.asarray(bayer, dtype=np.float32)) - black
    return np.clip(linear / scale, 0.0, 1.0)


def bayer_luma_bin2(linear: np.ndarray) -> np.ndarray:
    """2×2 bin of RGGB to a luma-like plane for translation estimation."""
    plane = even_trim(linear)
    red = plane[0::2, 0::2]
    green_r = plane[0::2, 1::2]
    green_b = plane[1::2, 0::2]
    blue = plane[1::2, 1::2]
    return (red + green_r + green_b + blue) * 0.25


def snap_even(value: int) -> int:
    return int(value) - (int(value) % 2)


def crop_even(arr: np.ndarray, y: int, x: int, size: int) -> np.ndarray:
    """Crop size×size with even origin so Bayer phase matches the full frame."""
    if size < 2 or size % 2 != 0:
        raise ValueError(f"patch size must be even and >= 2, got {size}")
    y = snap_even(y)
    x = snap_even(x)
    height, width = arr.shape[:2]
    if y < 0 or x < 0 or y + size > height or x + size > width:
        raise ValueError(f"crop out of bounds: y={y} x={x} size={size} shape={arr.shape}")
    return arr[y : y + size, x : x + size]


def iter_even_grid(height: int, width: int, size: int, stride: int | None = None) -> Iterator[tuple[int, int]]:
    """Non-overlapping (or strided) even-aligned top-left coordinates."""
    if size < 2 or size % 2 != 0:
        raise ValueError(f"patch size must be even and >= 2, got {size}")
    if stride is None:
        stride = size
    if stride < 2 or stride % 2 != 0:
        raise ValueError(f"stride must be even and >= 2, got {stride}")
    for y in range(0, height - size + 1, stride):
        for x in range(0, width - size + 1, stride):
            yield snap_even(y), snap_even(x)
