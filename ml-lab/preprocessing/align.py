"""Conservative Bayer/linear translation align. Fail closed; do not emit garbage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np

from preprocessing.bayer import bayer_luma_bin2, even_trim

MAX_SHIFT_BAYER = 32
MIN_RESPONSE = 0.08
MIN_OVERLAP_FRACTION = 0.5


class AlignError(RuntimeError):
    """Alignment failed; caller must skip rather than invent a result."""


@dataclass(frozen=True)
class AlignShift:
    ok: bool
    dy: int
    dx: int
    method: str | None
    response: float | None
    reason: str | None = None


def _import_cv2():
    try:
        import cv2  # type: ignore
    except ImportError as exc:
        raise AlignError(
            "未安装 opencv-python-headless。对齐需要它（Bayer/线性域相位相关或 ECC）。"
            "请执行: pip install -r ml-lab/requirements.txt"
        ) from exc
    return cv2


def _normalize_luma(luma: np.ndarray) -> np.ndarray:
    plane = np.asarray(luma, dtype=np.float32)
    mean = float(plane.mean())
    if mean <= 1e-8:
        raise AlignError("luma mean is ~0; cannot align empty/black frames")
    plane = plane / mean
    std = float(plane.std())
    if std <= 1e-6:
        raise AlignError("luma has no contrast; alignment would be unreliable")
    return plane


def _phase_shift(ref_luma: np.ndarray, src_luma: np.ndarray) -> tuple[float, float, float]:
    cv2 = _import_cv2()
    height, width = ref_luma.shape[:2]
    window = cv2.createHanningWindow((width, height), cv2.CV_32F)
    shift, response = cv2.phaseCorrelate(
        np.ascontiguousarray(ref_luma, dtype=np.float32),
        np.ascontiguousarray(src_luma, dtype=np.float32),
        window,
    )
    # OpenCV returns (dx, dy) of src relative to ref, in luma pixels.
    dx, dy = float(shift[0]), float(shift[1])
    return dy, dx, float(response)


def _ecc_shift(ref_luma: np.ndarray, src_luma: np.ndarray) -> tuple[float, float, float]:
    cv2 = _import_cv2()
    warp = np.eye(2, 3, dtype=np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-5)
    try:
        cc, warp = cv2.findTransformECC(
            np.ascontiguousarray(ref_luma, dtype=np.float32),
            np.ascontiguousarray(src_luma, dtype=np.float32),
            warp,
            cv2.MOTION_TRANSLATION,
            criteria,
            None,
            1,
        )
    except cv2.error as exc:
        raise AlignError(f"ECC failed: {exc}") from exc
    dx = float(warp[0, 2])
    dy = float(warp[1, 2])
    return dy, dx, float(cc)


def _to_even_bayer_shift(dy_luma: float, dx_luma: float, max_shift: int) -> tuple[int, int]:
    dy = int(round(dy_luma)) * 2
    dx = int(round(dx_luma)) * 2
    if abs(dy) > max_shift or abs(dx) > max_shift:
        raise AlignError(f"shift too large: dy={dy} dx={dx} (max {max_shift})")
    return dy, dx


def estimate_even_translation(
    ref_linear: np.ndarray,
    src_linear: np.ndarray,
    max_shift: int = MAX_SHIFT_BAYER,
) -> AlignShift:
    """Estimate even-pixel translation that maps src onto ref.

    Works on 2×2-binned luma so the returned Bayer shift is always even.
    Sign: src[y - dy, x - dx] ≈ ref[y, x].
    """
    try:
        _import_cv2()
        ref = _normalize_luma(bayer_luma_bin2(even_trim(ref_linear)))
        src = _normalize_luma(bayer_luma_bin2(even_trim(src_linear)))
        if ref.shape != src.shape:
            raise AlignError(f"shape mismatch: {ref.shape} vs {src.shape}")

        method = "phase_correlate"
        dy_luma, dx_luma, response = _phase_shift(ref, src)
        if response < MIN_RESPONSE:
            method = "ecc"
            dy_luma, dx_luma, response = _ecc_shift(ref, src)
            if response < MIN_RESPONSE:
                raise AlignError(f"weak alignment response={response:.4f}")

        # phaseCorrelate: shift of src2 relative to src1. src2=src, src1=ref.
        # If src is ref translated by +s, response is +s. To map src back onto
        # ref we apply -s. ECC warp maps input(src) → template(ref), already -s
        # in translation. Unify after measuring overlap error.
        dy_pc, dx_pc = _to_even_bayer_shift(dy_luma, dx_luma, max_shift)
        if method == "phase_correlate":
            candidates = [(-dy_pc, -dx_pc), (dy_pc, dx_pc)]
        else:
            candidates = [(dy_pc, dx_pc), (-dy_pc, -dx_pc)]
        dy, dx = _pick_better_shift(ref_linear, src_linear, candidates)
        return AlignShift(ok=True, dy=dy, dx=dx, method=method, response=response)
    except AlignError as exc:
        return AlignShift(ok=False, dy=0, dx=0, method=None, response=None, reason=str(exc))


def _overlap_mse(ref: np.ndarray, src: np.ndarray, dy: int, dx: int) -> float:
    box = common_overlap(ref.shape, [(0, 0), (dy, dx)])
    if box is None:
        return float("inf")
    (y0, y1, x0, x1) = box
    ref_c = crop_with_shift(ref, 0, 0, y0, y1, x0, x1)
    src_c = crop_with_shift(src, dy, dx, y0, y1, x0, x1)
    if ref_c.size == 0:
        return float("inf")
    return float(np.mean((ref_c - src_c) ** 2))


def _pick_better_shift(
    ref: np.ndarray,
    src: np.ndarray,
    candidates: list[tuple[int, int]],
) -> tuple[int, int]:
    scored = [( _overlap_mse(ref, src, dy, dx), dy, dx) for dy, dx in candidates]
    scored.sort(key=lambda t: t[0])
    if not np.isfinite(scored[0][0]):
        raise AlignError("no overlap after estimated shift")
    return scored[0][1], scored[0][2]


def common_overlap(
    shape: tuple[int, ...],
    shifts: Iterable[tuple[int, int]],
) -> tuple[int, int, int, int] | None:
    """Overlap in reference coordinates after applying each (dy, dx) to a frame."""
    height, width = int(shape[0]), int(shape[1])
    y0 = 0
    x0 = 0
    y1 = height
    x1 = width
    for dy, dx in shifts:
        y0 = max(y0, dy)
        x0 = max(x0, dx)
        y1 = min(y1, height + dy)
        x1 = min(x1, width + dx)
    if y1 - y0 < 2 or x1 - x0 < 2:
        return None
    # Keep even origin and even size for Bayer phase.
    y0 += y0 % 2
    x0 += x0 % 2
    y1 -= (y1 - y0) % 2
    x1 -= (x1 - x0) % 2
    if y1 - y0 < 2 or x1 - x0 < 2:
        return None
    return y0, y1, x0, x1


def overlap_is_large_enough(shape: tuple[int, ...], box: tuple[int, int, int, int]) -> bool:
    height, width = int(shape[0]), int(shape[1])
    y0, y1, x0, x1 = box
    area = (y1 - y0) * (x1 - x0)
    return area >= MIN_OVERLAP_FRACTION * height * width


def crop_with_shift(
    arr: np.ndarray,
    dy: int,
    dx: int,
    y0: int,
    y1: int,
    x0: int,
    x1: int,
) -> np.ndarray:
    """Crop the reference-coordinate window after translating arr by (dy, dx)."""
    return arr[y0 - dy : y1 - dy, x0 - dx : x1 - dx]


def align_stack(frames: list[np.ndarray]) -> tuple[list[np.ndarray], list[AlignShift], tuple[int, int, int, int]]:
    """Align frames[1:] to frames[0]. Returns cropped stack, shifts, overlap box."""
    if len(frames) < 2:
        raise AlignError("N<2; skip average")
    ref = even_trim(frames[0])
    shifts = [AlignShift(ok=True, dy=0, dx=0, method="reference", response=1.0)]
    for src in frames[1:]:
        result = estimate_even_translation(ref, even_trim(src))
        if not result.ok:
            raise AlignError(result.reason or "align failed")
        shifts.append(result)

    pairs = [(s.dy, s.dx) for s in shifts]
    box = common_overlap(ref.shape, pairs)
    if box is None or not overlap_is_large_enough(ref.shape, box):
        raise AlignError("common overlap too small after alignment")
    y0, y1, x0, x1 = box
    cropped = [crop_with_shift(even_trim(f), s.dy, s.dx, y0, y1, x0, x1) for f, s in zip(frames, shifts)]
    return cropped, shifts, box
