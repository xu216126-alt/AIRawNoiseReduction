"""RGGB pack/unpack. Training stays in Bayer domain; do not demosaic first."""

from __future__ import annotations

import numpy as np

PACK_CHANNELS = 4


def pack_rggb(bayer: np.ndarray) -> np.ndarray:
    """(H, W) mosaic → (4, H/2, W/2) as R, G1, G2, B. H and W must be even."""
    plane = np.asarray(bayer, dtype=np.float32)
    if plane.ndim != 2:
        raise ValueError(f"Bayer mosaic must be 2D, got shape {plane.shape}")
    height, width = plane.shape
    if height % 2 != 0 or width % 2 != 0:
        raise ValueError(f"Bayer size must be even, got {plane.shape}")
    red = plane[0::2, 0::2]
    green_r = plane[0::2, 1::2]
    green_b = plane[1::2, 0::2]
    blue = plane[1::2, 1::2]
    return np.stack([red, green_r, green_b, blue], axis=0)


def unpack_rggb(packed: np.ndarray) -> np.ndarray:
    """(4, H, W) → (2H, 2W) RGGB mosaic."""
    arr = np.asarray(packed, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[0] != PACK_CHANNELS:
        raise ValueError(f"packed Bayer must be (4, H, W), got {arr.shape}")
    _, height, width = arr.shape
    mosaic = np.empty((height * 2, width * 2), dtype=np.float32)
    mosaic[0::2, 0::2] = arr[0]
    mosaic[0::2, 1::2] = arr[1]
    mosaic[1::2, 0::2] = arr[2]
    mosaic[1::2, 1::2] = arr[3]
    return mosaic
