"""Pair pipeline tests with a fake Bayer loader (no real ARW)."""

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
SCRIPT = ROOT / "scripts" / "build_pairs.py"

if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from datasets.discover import parse_raw_filename  # noqa: E402
from datasets.pipeline import build_dataset, main  # noqa: E402
from preprocessing.bayer import to_linear  # noqa: E402

try:
    import cv2  # type: ignore  # noqa: F401
    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False


def _textured(height: int = 64, width: int = 80, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:height, 0:width]
    base = 4000 + 2000 * (x / width) + 1000 * (y / height)
    base = base + 400 * np.sin(x / 3.0) * np.cos(y / 4.0)
    base = base + rng.normal(0, 8, size=base.shape)
    return np.clip(base, 512, 16000).astype(np.uint16)


def fake_loader(path: Path):
    parsed = parse_raw_filename(path.name)
    assert parsed is not None
    base = _textured(seed=parsed.iso)
    if parsed.frame_index == 2:
        shifted = np.zeros_like(base)
        shifted[2:, 4:] = base[:-2, :-4]
        base = shifted
    meta = {
        "black_level": [512, 512, 512, 512],
        "white_level": 16380,
        "cfa_pattern": "RGGB",
        "iso": parsed.iso,
        "width": 80,
        "height": 64,
    }
    return base, meta


def _touch_arw(dir_path: Path, name: str) -> None:
    dir_path.mkdir(parents=True, exist_ok=True)
    (dir_path / name).write_bytes(b"")


@unittest.skipUnless(_HAS_CV2, "opencv-python-headless not installed")
class PipelineTests(unittest.TestCase):
    def test_loo_n2_and_n1_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "a6700"
            scene = root / "scene01"
            _touch_arw(scene, "scene01_f01_iso3200.ARW")
            _touch_arw(scene, "scene01_f02_iso3200.ARW")
            _touch_arw(scene, "scene01_f01_iso10000.ARW")
            _touch_arw(scene, "scene01_f01_iso100.ARW")
            out = Path(tmp) / "generated"
            manifest = build_dataset(root, out, loader=fake_loader, cross_iso=True)

            by_iso = {g["iso"]: g for g in manifest["groups"]}
            self.assertEqual(by_iso[3200]["status"], "ok")
            self.assertEqual(by_iso[10000]["status"], "skipped")
            self.assertEqual(by_iso[10000]["skip_reason"], "n_lt_2")
            self.assertEqual(by_iso[100]["status"], "skipped")

            loo_f01 = out / "scene01" / "iso3200" / "pairs" / "loo_f01" / "pair.json"
            payload = json.loads(loo_f01.read_text(encoding="utf-8"))
            self.assertEqual(payload["strategy"], "leave_one_out")
            self.assertFalse(payload["noisy"]["included_in_clean"])
            self.assertEqual(payload["clean"]["frames"], ["f02"])
            self.assertEqual(payload["clean"]["kind"], "single_other_frame")

            noisy = np.load(str(out / "scene01" / "iso3200" / "pairs" / "loo_f01" / "noisy.npy"))
            clean = np.load(str(out / "scene01" / "iso3200" / "pairs" / "loo_f01" / "clean.npy"))
            self.assertEqual(noisy.shape, clean.shape)
            self.assertEqual(noisy.dtype, np.float32)
            # Leakage guard: clean must not be the mean of noisy+clean.
            average = np.load(str(out / "scene01" / "iso3200" / "average.npy"))
            self.assertFalse(np.allclose(clean, average))

            cross = [
                p
                for p in manifest["pairs"]
                if p.get("strategy") == "cross_iso_average" or "clean_iso3200" in p["pair_id"]
            ]
            self.assertTrue(any("iso10000" in p["pair_id"] for p in cross))

    def test_linear_range(self) -> None:
        raw, meta = fake_loader(Path("scene01_f01_iso3200.ARW"))
        linear = to_linear(raw, meta["black_level"], meta["white_level"])
        self.assertGreaterEqual(float(linear.min()), 0.0)
        self.assertLessEqual(float(linear.max()), 1.0)


class PairCliTests(unittest.TestCase):
    def test_no_args_fails(self) -> None:
        self.assertEqual(main([]), 2)

    def test_missing_dir_fails(self) -> None:
        self.assertEqual(main(["/definitely/missing/a6700"]), 1)

    def test_empty_dir_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main([tmp]), 1)

    def test_subprocess_no_args(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("未提供", proc.stderr)


if __name__ == "__main__":
    unittest.main()
