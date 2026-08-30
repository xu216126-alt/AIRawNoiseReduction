"""Leave-one-out patch discovery and 4-ch pack tests. No real ARW."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ML_LAB = Path(__file__).resolve().parents[1]
if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from training.dataset import collect_patch_refs, find_loo_patch_dirs, is_loo_pair_dir_name  # noqa: E402
from training.pack import pack_rggb, unpack_rggb  # noqa: E402


def _write_pair_dir(root: Path, name: str, n: int = 2, size: int = 32, seed: int = 0) -> Path:
    dest = root / name
    dest.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    patches = []
    for i in range(n):
        noisy = rng.random((size, size), dtype=np.float32)
        clean = np.clip(noisy - 0.04, 0.0, 1.0).astype(np.float32)
        noisy_name = f"{i:04d}_noisy.npy"
        clean_name = f"{i:04d}_clean.npy"
        np.save(str(dest / noisy_name), noisy)
        np.save(str(dest / clean_name), clean)
        patches.append(
            {
                "index": i,
                "y": 0,
                "x": 0,
                "size": size,
                "noisy_npy": noisy_name,
                "clean_npy": clean_name,
            }
        )
    payload = {"pair_id": name, "n_patches": n, "patches": patches}
    (dest / "index.json").write_text(json.dumps(payload), encoding="utf-8")
    return dest


class LooFilterTests(unittest.TestCase):
    def test_name_rules(self) -> None:
        self.assertTrue(is_loo_pair_dir_name("scene02_iso3200_loo_f01"))
        self.assertTrue(is_loo_pair_dir_name("scene03_iso6400_loo_f12"))
        self.assertFalse(is_loo_pair_dir_name("scene02_iso3200_cross-iso_foo"))
        self.assertFalse(is_loo_pair_dir_name("scene02_noisy_iso3200_f01__clean_iso100_avg"))
        self.assertFalse(is_loo_pair_dir_name("scene02_cross_iso_bar"))
        self.assertFalse(is_loo_pair_dir_name("scene01_iso3200_loo_f01"))
        self.assertFalse(is_loo_pair_dir_name("random_patches"))

    def test_collects_loo_excludes_cross_iso_and_scene01(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_pair_dir(root, "scene02_iso3200_loo_f01", n=2)
            _write_pair_dir(root, "scene02_iso6400_loo_f02", n=1)
            _write_pair_dir(root, "scene02_iso3200_cross-iso_x", n=2)
            _write_pair_dir(root, "scene02_noisy_iso6400_f01__clean_iso100_avg", n=2)
            _write_pair_dir(root, "scene01_iso3200_loo_f01", n=3)
            dirs = [p.name for p in find_loo_patch_dirs(root)]
            self.assertEqual(dirs, ["scene02_iso3200_loo_f01", "scene02_iso6400_loo_f02"])
            refs = collect_patch_refs(root)
            self.assertEqual(len(refs), 3)
            self.assertTrue(all("_loo_" in r.pair_id for r in refs))
            self.assertFalse(any("cross" in r.pair_id for r in refs))
            self.assertFalse(any(r.pair_id.startswith("scene01_") for r in refs))

    def test_limit_patches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_pair_dir(root, "scene02_iso3200_loo_f01", n=8)
            self.assertEqual(len(collect_patch_refs(root)), 8)
            limited = collect_patch_refs(root, limit=3)
            self.assertEqual(len(limited), 3)
            self.assertEqual([r.index for r in limited], [0, 1, 2])

    def test_empty_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(collect_patch_refs(Path(tmp)), [])


class PackTests(unittest.TestCase):
    def test_pack_unpack_256(self) -> None:
        rng = np.random.default_rng(1)
        mosaic = rng.random((256, 256), dtype=np.float32)
        packed = pack_rggb(mosaic)
        self.assertEqual(packed.shape, (4, 128, 128))
        self.assertTrue(np.allclose(unpack_rggb(packed), mosaic))
        self.assertTrue(np.allclose(packed[0], mosaic[0::2, 0::2]))


if __name__ == "__main__":
    unittest.main()
