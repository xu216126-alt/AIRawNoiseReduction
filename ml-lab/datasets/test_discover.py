"""Phase 1 discover tests. Fake filenames only; no real ARW required."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ML_LAB = ROOT / "ml-lab"
SCRIPT = ROOT / "scripts" / "list_raw_dataset.py"

if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from datasets.discover import parse_raw_filename, scan_arw, main  # noqa: E402


class ParseNameTests(unittest.TestCase):
    def test_confirmed_scene01_name(self) -> None:
        parsed = parse_raw_filename("scene01_f01_iso3200.ARW")
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.scene, "scene01")
        self.assertEqual(parsed.frame, "f01")
        self.assertEqual(parsed.frame_index, 1)
        self.assertEqual(parsed.iso, 3200)

    def test_lowercase_arw_and_iso10000(self) -> None:
        parsed = parse_raw_filename("scene01_f02_iso10000.arw")
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.iso, 10000)
        self.assertEqual(parsed.frame_index, 2)

    def test_rejects_camera_default_name(self) -> None:
        self.assertIsNone(parse_raw_filename("DSC01234.ARW"))


class ScanTests(unittest.TestCase):
    def test_group_by_scene_and_iso(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scene = root / "scene01"
            scene.mkdir()
            names = [
                "scene01_f01_iso3200.ARW",
                "scene01_f02_iso3200.ARW",
                "scene01_f01_iso6400.ARW",
                "scene01_f01_iso100.ARW",
                "DSC09999.ARW",
            ]
            for name in names:
                (scene / name).write_bytes(b"")
            index = scan_arw(root)
            self.assertEqual(index.frame_count, 4)
            self.assertEqual(len(index.unmatched), 1)
            n_by_iso = {g.iso: g.n for g in index.groups}
            self.assertEqual(n_by_iso[3200], 2)
            self.assertEqual(n_by_iso[6400], 1)
            self.assertEqual(n_by_iso[100], 1)


class ListCliTests(unittest.TestCase):
    def test_no_args_fails(self) -> None:
        self.assertEqual(main([]), 2)

    def test_missing_dir_fails(self) -> None:
        self.assertEqual(main(["/definitely/missing/a6700"]), 1)

    def test_empty_dir_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main([tmp]), 1)

    def test_lists_fake_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scene01").mkdir()
            (root / "scene01" / "scene01_f01_iso3200.ARW").write_bytes(b"")
            (root / "scene01" / "scene01_f02_iso3200.ARW").write_bytes(b"")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), str(root), "--json"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["frame_count"], 2)
        self.assertEqual(payload["groups"][0]["n"], 2)


if __name__ == "__main__":
    unittest.main()
