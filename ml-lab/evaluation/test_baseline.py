"""Traditional baseline + compare interface on mock Bayer. No ARW."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ML_LAB = Path(__file__).resolve().parents[1]
if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from evaluation.baseline import gaussian_bayer, identity_bayer  # noqa: E402
from evaluation.compare import compare_refs, format_table, main  # noqa: E402
from evaluation.metrics import score_pair  # noqa: E402
from training.dataset import collect_patch_refs  # noqa: E402
from training.test_dataset import _write_pair_dir  # noqa: E402

try:
    import cv2  # noqa: F401

    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False


class MetricsTests(unittest.TestCase):
    def test_identity_zero_error(self) -> None:
        rng = np.random.default_rng(5)
        mosaic = rng.random((256, 256), dtype=np.float32)
        scores = score_pair(identity_bayer(mosaic), mosaic)
        self.assertAlmostEqual(scores["l1"], 0.0, places=6)
        self.assertAlmostEqual(scores["mse"], 0.0, places=6)
        self.assertGreaterEqual(scores["psnr"], 90.0)


@unittest.skipUnless(_HAS_CV2, "opencv-python-headless not installed")
class BaselineTests(unittest.TestCase):
    def test_gaussian_shape_and_compare(self) -> None:
        rng = np.random.default_rng(6)
        mosaic = rng.random((256, 256), dtype=np.float32)
        out = gaussian_bayer(mosaic, sigma=1.0)
        self.assertEqual(out.shape, (256, 256))
        self.assertEqual(out.dtype, np.float32)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_pair_dir(root, "scene03_iso3200_loo_f01", n=3, size=32, seed=7)
            refs = collect_patch_refs(root, limit=2)
            self.assertEqual(len(refs), 2)
            payload = compare_refs(refs, ckpt=None, sigma=0.8)
            self.assertEqual(payload["n_patches"], 2)
            self.assertIn("identity", payload["methods"])
            self.assertIn("gaussian", payload["methods"])
            self.assertNotIn("ai_v001", payload["methods"])
            self.assertIsNotNone(payload["methods"]["gaussian"]["l1"])
            table = format_table(payload)
            self.assertIn("gaussian", table)

    def test_cli_empty_and_missing(self) -> None:
        self.assertEqual(main([]), 2)
        self.assertEqual(main(["--val", "/definitely/missing/patches"]), 1)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["--val", tmp]), 1)
            _write_pair_dir(Path(tmp), "scene03_iso3200_loo_f01", n=2, size=16, seed=8)
            self.assertEqual(main(["--val", tmp, "--limit-patches", "1"]), 0)


if __name__ == "__main__":
    unittest.main()
