"""Simple reconstruction metrics on linear Bayer in [0, 1]."""

from __future__ import annotations

from typing import Any

import numpy as np


def mse(pred: np.ndarray, ref: np.ndarray) -> float:
    pred_a = np.asarray(pred, dtype=np.float64)
    ref_a = np.asarray(ref, dtype=np.float64)
    return float(np.mean((pred_a - ref_a) ** 2))


def l1(pred: np.ndarray, ref: np.ndarray) -> float:
    pred_a = np.asarray(pred, dtype=np.float64)
    ref_a = np.asarray(ref, dtype=np.float64)
    return float(np.mean(np.abs(pred_a - ref_a)))


def psnr(pred: np.ndarray, ref: np.ndarray, max_val: float = 1.0) -> float:
    err = mse(pred, ref)
    if err <= 1e-12:
        return 99.0
    return float(10.0 * np.log10((max_val ** 2) / err))


def score_pair(pred: np.ndarray, ref: np.ndarray) -> dict[str, float]:
    return {
        "l1": l1(pred, ref),
        "mse": mse(pred, ref),
        "psnr": psnr(pred, ref),
    }


def mean_scores(rows: list[dict[str, float]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0, "l1": None, "mse": None, "psnr": None}
    return {
        "n": len(rows),
        "l1": float(np.mean([r["l1"] for r in rows])),
        "mse": float(np.mean([r["mse"] for r in rows])),
        "psnr": float(np.mean([r["psnr"] for r in rows])),
    }
