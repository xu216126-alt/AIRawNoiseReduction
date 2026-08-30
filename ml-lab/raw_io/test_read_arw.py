"""Phase 0 tests that do not require a real A6700 ARW."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ML_LAB = ROOT / "ml-lab"
SCRIPT = ROOT / "scripts" / "read_arw.py"

if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from raw_io.read_arw import (  # noqa: E402
    cfa_pattern_name,
    extract_metadata,
    infer_bit_depth,
    main,
)


class FakeSizes:
    raw_width = 100
    raw_height = 68
    width = 96
    height = 64


class FakeRaw:
    raw_image_visible = type("Arr", (), {"shape": (64, 96), "dtype": type("D", (), {"itemsize": 2})()})()
    raw_pattern = [[0, 1], [1, 2]]
    color_desc = b"RGBG"
    black_level_per_channel = [512, 512, 512, 512]
    white_level = 15360
    sizes = FakeSizes()


class MetadataTests(unittest.TestCase):
    def test_cfa_rggb(self) -> None:
        self.assertEqual(cfa_pattern_name("RGBG", [[0, 1], [1, 2]]), "RGGB")

    def test_bit_depth_from_white_level(self) -> None:
        self.assertEqual(infer_bit_depth(15360, 16), 14)

    def test_extract_metadata_from_mock(self) -> None:
        meta = extract_metadata(
            FakeRaw(),
            Path("sample.ARW"),
            exif={"iso": 6400, "orientation": 1, "camera_make": "SONY", "camera_model": "ILCE-6700"},
        )
        self.assertEqual(meta["decoder"], "rawpy/LibRaw")
        self.assertEqual(meta["width"], 96)
        self.assertEqual(meta["height"], 64)
        self.assertEqual(meta["bit_depth"], 14)
        self.assertEqual(meta["cfa_pattern"], "RGGB")
        self.assertEqual(meta["iso"], 6400)
        self.assertEqual(meta["black_level"], [512, 512, 512, 512])
        self.assertEqual(meta["white_level"], 15360)
        self.assertEqual(meta["orientation"], 1)
        self.assertEqual(meta["camera"], "SONY ILCE-6700")


class CliTests(unittest.TestCase):
    def test_module_entry_exists(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue((ML_LAB / "raw_io" / "read_arw.py").is_file())

    def test_no_args_fails_with_usage(self) -> None:
        code = main([])
        self.assertEqual(code, 2)

    def test_missing_file_fails(self) -> None:
        code = main(["/definitely/missing/A6700.ARW"])
        self.assertEqual(code, 1)

    def test_help_exits_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("ARW", proc.stdout)

    def test_subprocess_no_args_nonzero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("未提供 ARW", proc.stderr)

    def test_subprocess_missing_file_nonzero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "not-a-real-file.ARW"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("文件不存在", proc.stderr)

    def test_non_raw_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "fake.ARW"
            fake.write_text("not-an-arw", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), str(fake)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(proc.returncode, 0)
        self.assertTrue("无法读取" in proc.stderr or "未安装 rawpy" in proc.stderr)


if __name__ == "__main__":
    unittest.main()
