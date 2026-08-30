"""Verification-only RGB preview from Bayer. Not a product demosaic, not training input."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from training.pack import pack_rggb, unpack_rggb


def packed_to_preview_rgb(packed: np.ndarray) -> np.ndarray:
    """(4, H, W) → uint8 RGB at packed resolution (R, (G1+G2)/2, B)."""
    arr = np.asarray(packed, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[0] != 4:
        raise ValueError(f"packed preview expects (4, H, W), got {arr.shape}")
    red, green_r, green_b, blue = arr
    rgb = np.stack([red, (green_r + green_b) * 0.5, blue], axis=-1)
    return _to_u8(rgb)


def bayer_to_preview_rgb(bayer: np.ndarray) -> np.ndarray:
    if bayer.ndim == 3 and bayer.shape[0] == 4:
        return packed_to_preview_rgb(bayer)
    return packed_to_preview_rgb(pack_rggb(bayer))


def _to_u8(rgb: np.ndarray) -> np.ndarray:
    clipped = np.clip(rgb, 0.0, 1.0)
    return np.round(clipped * 255.0).astype(np.uint8)


def stack_row(images: list[np.ndarray], gap: int = 4) -> np.ndarray:
    height = min(im.shape[0] for im in images)
    width = sum(im.shape[1] for im in images) + gap * (len(images) - 1)
    canvas = np.full((height, width, 3), 32, dtype=np.uint8)
    x = 0
    for im in images:
        canvas[:, x : x + im.shape[1]] = im[:height, : im.shape[1]]
        x += im.shape[1] + gap
    return canvas


def save_preview_row(path: Path, mosaics: list[np.ndarray]) -> Path:
    """Save noisy | pred | clean (and optional extra) as a side-by-side JPEG."""
    from PIL import Image

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rgb_row = stack_row([bayer_to_preview_rgb(m) for m in mosaics])
    Image.fromarray(rgb_row, mode="RGB").save(path, quality=90)
    return path


def as_mosaic(array: np.ndarray) -> np.ndarray:
    arr = np.asarray(array, dtype=np.float32)
    if arr.ndim == 3 and arr.shape[0] == 4:
        return unpack_rggb(arr)
    if arr.ndim == 2:
        return arr
    raise ValueError(f"cannot interpret array of shape {arr.shape} as Bayer")
