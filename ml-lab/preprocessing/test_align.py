"""Bayer alignment / pairing tests on synthetic arrays."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ML_LAB = Path(__file__).resolve().parents[1]
if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from preprocessing.align import AlignError, align_stack, estimate_even_translation  # noqa: E402
from preprocessing.bayer import crop_even, snap_even, to_linear  # noqa: E402
from preprocessing.pairs import leave_one_out_pairs  # noqa: E402


def _textured_bayer(height: int = 64, width: int = 80, seed: int = 0) -> np.ndarray:
    """Spatially unique texture; smooth ramps are a bad registration target."""
    rng = np.random.default_rng(seed)
    img = rng.normal(0.5, 0.12, size=(height, width)).astype(np.float32)
    for _ in range(12):
        cy = int(rng.integers(10, height - 10))
        cx = int(rng.integers(10, width - 10))
        yy, xx = np.ogrid[:height, :width]
        img += 0.45 * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / 12.0)
    return np.clip(img, 0.0, 1.0).astype(np.float32)


def _opencv_available() -> bool:
    try:
        import cv2  # noqa: F401
    except ImportError:
        return False
    return True


class BayerHelperTests(unittest.TestCase):
    def test_to_linear_black_white(self) -> None:
        raw = np.full((8, 8), 512 + 7934, dtype=np.uint16)
        linear = to_linear(raw, [512, 512, 512, 512], 16380)
        self.assertEqual(linear.dtype, np.float32)
        self.assertTrue(np.all((linear > 0.4) & (linear < 0.6)))

    def test_crop_even_snaps_odd_origin(self) -> None:
        arr = np.arange(16 * 16, dtype=np.float32).reshape(16, 16)
        patch = crop_even(arr, 3, 5, 8)
        self.assertEqual(patch.shape, (8, 8))
        self.assertEqual(snap_even(3), 2)
        self.assertEqual(snap_even(5), 4)
        self.assertTrue(np.array_equal(patch, arr[2:10, 4:12]))

    def test_odd_size_rejected(self) -> None:
        arr = np.zeros((16, 16), dtype=np.float32)
        with self.assertRaises(ValueError):
            crop_even(arr, 0, 0, 255)


class LoOTests(unittest.TestCase):
    def test_n1_empty(self) -> None:
        self.assertEqual(leave_one_out_pairs(1), [])

    def test_n2_is_other_frame_not_self(self) -> None:
        pairs = leave_one_out_pairs(2)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs[0].noisy_index, 0)
        self.assertEqual(pairs[0].clean_indices, (1,))
        self.assertEqual(pairs[1].noisy_index, 1)
        self.assertEqual(pairs[1].clean_indices, (0,))
        for pair in pairs:
            self.assertNotIn(pair.noisy_index, pair.clean_indices)


@unittest.skipUnless(_opencv_available(), "opencv-python-headless not installed")
class AlignTests(unittest.TestCase):
    def test_recovers_even_shift(self) -> None:
        ref = _textured_bayer()
        src = np.zeros_like(ref)
        src[2:, 4:] = ref[:-2, :-4]
        result = estimate_even_translation(ref, src)
        self.assertTrue(result.ok, result.reason)
        self.assertEqual(result.dy % 2, 0)
        self.assertEqual(result.dx % 2, 0)
        self.assertEqual((result.dy, result.dx), (-2, -4))

    def test_uniform_fails_closed(self) -> None:
        ref = np.full((64, 80), 0.3, dtype=np.float32)
        src = np.full((64, 80), 0.3, dtype=np.float32)
        result = estimate_even_translation(ref, src)
        self.assertFalse(result.ok)
        self.assertIsNotNone(result.reason)

    def test_align_stack_and_average(self) -> None:
        ref = _textured_bayer()
        src = np.zeros_like(ref)
        src[2:, 4:] = ref[:-2, :-4]
        cropped, shifts, box = align_stack([ref, src])
        self.assertEqual(len(cropped), 2)
        self.assertEqual(cropped[0].shape, cropped[1].shape)
        self.assertTrue(shifts[1].ok)
        mse = float(np.mean((cropped[0] - cropped[1]) ** 2))
        self.assertLess(mse, 1e-4)
        self.assertGreater(box[1] - box[0], 32)

    def test_n1_stack_raises(self) -> None:
        with self.assertRaises(AlignError):
            align_stack([_textured_bayer()])


if __name__ == "__main__":
    unittest.main()
