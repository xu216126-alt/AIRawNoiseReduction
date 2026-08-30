"""Train / infer CLI tests. Mock Bayer only; skip train loop if no torch."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ML_LAB = ROOT / "ml-lab"
SCRIPT = ROOT / "scripts" / "train_denoise.py"
INFER = ROOT / "scripts" / "infer_patch.py"

if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from training.dataset import collect_patch_refs  # noqa: E402
from training.test_dataset import _write_pair_dir  # noqa: E402
from training.train import main  # noqa: E402

try:
    import torch  # noqa: F401

    _HAS_TORCH = True
except ImportError:
    _HAS_TORCH = False


class TrainCliTests(unittest.TestCase):
    def test_no_args_fails(self) -> None:
        self.assertEqual(main([]), 2)

    def test_missing_dir_fails(self) -> None:
        self.assertEqual(main(["--train", "/definitely/missing/patches"]), 1)

    def test_empty_dir_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["--train", tmp]), 1)

    def test_only_cross_iso_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_pair_dir(root, "scene02_noisy_iso3200_f01__clean_iso100_avg", n=2)
            _write_pair_dir(root, "scene02_iso3200_cross-iso_x", n=2)
            self.assertEqual(collect_patch_refs(root), [])
            self.assertEqual(main(["--train", tmp]), 1)

    def test_help_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("limit-patches", proc.stdout)

    def test_infer_help_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(INFER), "--help"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("ckpt", proc.stdout)

    def test_infer_no_args_fails(self) -> None:
        from training.infer import main as infer_main

        self.assertEqual(infer_main([]), 2)


@unittest.skipUnless(_HAS_TORCH, "torch not installed")
class TrainLoopTests(unittest.TestCase):
    def test_limit_and_one_epoch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            train_root = tmp_path / "train"
            val_root = tmp_path / "val"
            _write_pair_dir(train_root, "scene02_iso3200_loo_f01", n=6, size=32, seed=3)
            _write_pair_dir(val_root, "scene03_iso3200_loo_f01", n=4, size=32, seed=4)
            out = tmp_path / "models" / "a6700" / "model-v001"
            code = main(
                [
                    "--train",
                    str(train_root),
                    "--val",
                    str(val_root),
                    "--epochs",
                    "1",
                    "--limit-patches",
                    "3",
                    "--batch-size",
                    "2",
                    "--preview",
                    "1",
                    "--compare-limit",
                    "2",
                    "--out",
                    str(out),
                    "--device",
                    "cpu",
                ]
            )
            self.assertEqual(code, 0)
            self.assertTrue((out / "weights.pt").is_file())
            config = json.loads((out / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["version"], "model-v001")
            self.assertEqual(config["input"], "packed_rggb_4ch")
            self.assertEqual(config["limit_patches"], 3)
            history = json.loads((out / "history.json").read_text(encoding="utf-8"))
            self.assertEqual(len(history), 1)
            self.assertTrue(np.isfinite(history[0]["train_l1"]))
            self.assertTrue(np.isfinite(history[0]["val_l1"]))

            from training.infer import main as infer_main

            noisy = next(train_root.rglob("*_noisy.npy"))
            infer_out = tmp_path / "denoised.npy"
            infer_code = infer_main(
                [
                    "--ckpt",
                    str(out / "weights.pt"),
                    "--input",
                    str(noisy),
                    "--out",
                    str(infer_out),
                    "--device",
                    "cpu",
                ]
            )
            self.assertEqual(infer_code, 0)
            pred = np.load(str(infer_out))
            self.assertEqual(pred.shape, (32, 32))


if __name__ == "__main__":
    unittest.main()
