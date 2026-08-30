"""Patch CLI tests with mock npy; no real ARW."""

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
SCRIPT = ROOT / "scripts" / "build_patches.py"

if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from preprocessing.patches import extract_patches, main  # noqa: E402


class ExtractTests(unittest.TestCase):
    def test_grid_even_and_paired(self) -> None:
        noisy = np.arange(32 * 32, dtype=np.float32).reshape(32, 32)
        clean = noisy + 1
        patches = extract_patches(noisy, clean, size=16)
        self.assertEqual(len(patches), 4)
        for item in patches:
            self.assertEqual(item["y"] % 2, 0)
            self.assertEqual(item["x"] % 2, 0)
            self.assertEqual(item["noisy"].shape, (16, 16))
            self.assertTrue(np.allclose(item["clean"], item["noisy"] + 1))


class PatchCliTests(unittest.TestCase):
    def test_no_args_fails(self) -> None:
        self.assertEqual(main([]), 2)

    def test_missing_dir_fails(self) -> None:
        self.assertEqual(main(["/definitely/missing/pairs"]), 1)

    def test_help_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("patch", proc.stdout.lower())

    def test_builds_from_npy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            noisy = tmp_path / "noisy.npy"
            clean = tmp_path / "clean.npy"
            out = tmp_path / "patches"
            np.save(str(noisy), np.ones((32, 32), dtype=np.float32))
            np.save(str(clean), np.zeros((32, 32), dtype=np.float32))
            code = main(["--noisy", str(noisy), "--clean", str(clean), "--size", "16", "--out", str(out)])
            self.assertEqual(code, 0)
            index = json.loads((out / "noisy" / "index.json").read_text(encoding="utf-8"))
            self.assertEqual(index["n_patches"], 4)

    def test_pair_dir_without_json_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code = main([tmp, "--size", "16"])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
