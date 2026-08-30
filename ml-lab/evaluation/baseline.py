"""Traditional Bayer-domain denoise. Compare against AI; not a product filter."""

from __future__ import annotations

import numpy as np

from training.pack import pack_rggb, unpack_rggb


def _require_cv2():
    try:
        import cv2  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "传统 baseline 需要 opencv-python-headless（已在 ml-lab/requirements.txt）。"
        ) from exc
    return cv2


def gaussian_packed(packed: np.ndarray, sigma: float = 1.0) -> np.ndarray:
    """Per-channel Gaussian on packed RGGB so Bayer phase is not mixed."""
    cv2 = _require_cv2()
    arr = np.asarray(packed, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[0] != 4:
        raise ValueError(f"expected packed (4, H, W), got {arr.shape}")
    out = np.empty_like(arr)
    for channel in range(4):
        out[channel] = cv2.GaussianBlur(arr[channel], ksize=(0, 0), sigmaX=float(sigma))
    return out


def gaussian_bayer(bayer: np.ndarray, sigma: float = 1.0) -> np.ndarray:
    return unpack_rggb(gaussian_packed(pack_rggb(bayer), sigma=sigma))


def identity_bayer(bayer: np.ndarray) -> np.ndarray:
    return np.asarray(bayer, dtype=np.float32)
