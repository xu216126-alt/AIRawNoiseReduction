"""Tiny residual model shape tests on mock 256×256 Bayer. No ARW."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ML_LAB = Path(__file__).resolve().parents[1]
if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from training.pack import pack_rggb  # noqa: E402

try:
    import torch

    from training.model import TinyBayerResDenoiser, build_model

    _HAS_TORCH = True
except ImportError:
    _HAS_TORCH = False


@unittest.skipUnless(_HAS_TORCH, "torch not installed")
class ModelShapeTests(unittest.TestCase):
    def test_forward_packed_shape(self) -> None:
        rng = np.random.default_rng(2)
        mosaic = rng.random((256, 256), dtype=np.float32)
        packed = torch.from_numpy(pack_rggb(mosaic)).unsqueeze(0)
        model = build_model(width=16, depth=3)
        model.eval()
        with torch.no_grad():
            out = model(packed)
        self.assertEqual(tuple(out.shape), (1, 4, 128, 128))
        self.assertTrue(torch.isfinite(out).all())

    def test_rejects_wrong_channels(self) -> None:
        model = TinyBayerResDenoiser()
        with self.assertRaises(ValueError):
            model(torch.zeros(1, 1, 32, 32))


if __name__ == "__main__":
    unittest.main()
