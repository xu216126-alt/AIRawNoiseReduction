#!/usr/bin/env python3
"""Phase 0: read Sony A6700 ARW via rawpy/LibRaw.

Prints structured metadata (width/height/bit depth/CFA/ISO/black/white/orientation).
Optionally writes Bayer .npy and a verification-only preview.

This is not a custom ARW decoder. This is not product demosaic.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

DECODER = "rawpy/LibRaw"
USAGE_HINT = """用法:
  python scripts/read_arw.py <A6700.ARW> [--json] [--save-bayer out.npy] [--preview preview.jpg]

将 Sony A6700 的 .ARW 放到 test-data/a6700/scene01/ 后重试。
命名：scene01_f01_iso3200.ARW
本入口在没有真实 ARW 时不会假装成功。
依赖: pip install -r ml-lab/requirements.txt
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="read_arw.py",
        description="Phase 0: 读取 Sony A6700 ARW，输出 Bayer RAW 与 metadata（rawpy/LibRaw）。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("arw_path", nargs="?", help="A6700 .ARW 文件路径")
    parser.add_argument("--json", action="store_true", help="以 JSON 打印 metadata")
    parser.add_argument(
        "--save-bayer",
        metavar="PATH",
        help="将 Bayer 阵列写成 .npy（uint16，visible area）",
    )
    parser.add_argument(
        "--preview",
        metavar="PATH",
        help="写出基础预览图（仅 Phase 0 验收，不是产品 demosaic）",
    )
    return parser


def _as_str(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").strip("\x00").strip()
    return str(value).strip() or None


def _as_list(value: Any) -> list[Any] | None:
    if value is None:
        return None
    try:
        return [int(x) if float(x).is_integer() else float(x) for x in list(value)]
    except TypeError:
        return None


def infer_bit_depth(white_level: float | int | None, dtype_bits: int | None) -> int | None:
    if white_level is not None and white_level > 1:
        return int(white_level).bit_length()
    return dtype_bits


def cfa_pattern_name(color_desc: Any, raw_pattern: Any) -> str | None:
    desc = _as_str(color_desc)
    if not desc:
        return None
    if raw_pattern is None:
        return desc
    try:
        chars: list[str] = []
        for row in range(2):
            for col in range(2):
                idx = int(raw_pattern[row][col])
                chars.append(desc[idx] if 0 <= idx < len(desc) else "?")
        return "".join(chars)
    except (TypeError, IndexError, ValueError):
        return desc


def read_exif_fields(path: Path) -> dict[str, Any]:
    """ISO / orientation / timestamp via exifread if installed. Not an ARW decoder."""
    fields: dict[str, Any] = {
        "iso": None,
        "orientation": None,
        "timestamp": None,
        "camera_make": None,
        "camera_model": None,
        "exif_source": None,
    }
    try:
        import exifread  # type: ignore
    except ImportError:
        return fields

    try:
        with path.open("rb") as handle:
            tags = exifread.process_file(handle, details=False)
    except OSError:
        return fields

    def _tag(*names: str) -> Any:
        for name in names:
            if name in tags:
                return tags[name]
        return None

    iso_tag = _tag("EXIF ISOSpeedRatings", "EXIF PhotographicSensitivity")
    if iso_tag is not None:
        try:
            fields["iso"] = int(str(iso_tag.values[0] if hasattr(iso_tag, "values") else iso_tag))
        except (TypeError, ValueError, IndexError):
            try:
                fields["iso"] = int(str(iso_tag))
            except (TypeError, ValueError):
                pass

    ori_tag = _tag("Image Orientation")
    if ori_tag is not None:
        values = getattr(ori_tag, "values", None)
        if values:
            try:
                fields["orientation"] = int(values[0])
            except (TypeError, ValueError):
                fields["orientation"] = str(ori_tag)
        else:
            fields["orientation"] = str(ori_tag)

    ts_tag = _tag("EXIF DateTimeOriginal", "Image DateTime")
    if ts_tag is not None:
        fields["timestamp"] = str(ts_tag)

    make = _tag("Image Make")
    model = _tag("Image Model")
    if make is not None:
        fields["camera_make"] = str(make)
    if model is not None:
        fields["camera_model"] = str(model)
    fields["exif_source"] = "exifread"
    return fields


def extract_metadata(raw: Any, path: Path, exif: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build the structured metadata object. `raw` is a rawpy.RawPy-like object."""
    sizes = getattr(raw, "sizes", None)
    visible = getattr(raw, "raw_image_visible", None)
    dtype_bits = None
    height = width = raw_height = raw_width = None
    if visible is not None:
        height, width = int(visible.shape[0]), int(visible.shape[1])
        dtype_bits = int(getattr(visible.dtype, "itemsize", 0) * 8) or None
    if sizes is not None:
        raw_width = int(getattr(sizes, "raw_width", 0) or 0) or None
        raw_height = int(getattr(sizes, "raw_height", 0) or 0) or None
        width = int(getattr(sizes, "width", 0) or 0) or width
        height = int(getattr(sizes, "height", 0) or 0) or height

    white_level = getattr(raw, "white_level", None)
    if white_level is not None:
        try:
            white_level = int(white_level)
        except (TypeError, ValueError):
            pass

    black = _as_list(getattr(raw, "black_level_per_channel", None))
    color_desc = _as_str(getattr(raw, "color_desc", None))
    pattern = getattr(raw, "raw_pattern", None)
    if pattern is not None:
        try:
            pattern = [list(map(int, row)) for row in pattern]
        except TypeError:
            pattern = None

    exif = exif or {}
    camera_bits = [exif.get("camera_make"), exif.get("camera_model")]
    camera = " ".join(part for part in camera_bits if part) or None

    return {
        "path": str(path),
        "decoder": DECODER,
        "camera": camera,
        "width": width,
        "height": height,
        "raw_width": raw_width,
        "raw_height": raw_height,
        "bit_depth": infer_bit_depth(white_level, dtype_bits),
        "storage_bits": dtype_bits,
        "cfa_pattern": cfa_pattern_name(color_desc, pattern),
        "color_desc": color_desc,
        "raw_pattern": pattern,
        "iso": exif.get("iso"),
        "black_level": black,
        "white_level": white_level,
        "orientation": exif.get("orientation"),
        "timestamp": exif.get("timestamp"),
        "preview_note": "optional --preview uses rawpy.postprocess for Phase 0 verification only",
    }


def peak_rss_mb() -> float | None:
    try:
        import resource
    except ImportError:
        return None
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if rss <= 0:
        return None
    # Linux ru_maxrss is KB; macOS is bytes.
    if sys.platform == "darwin":
        return round(rss / (1024 * 1024), 2)
    return round(rss / 1024.0, 2)


def print_metadata(meta: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return
    keys = [
        "path",
        "decoder",
        "camera",
        "width",
        "height",
        "raw_width",
        "raw_height",
        "bit_depth",
        "storage_bits",
        "cfa_pattern",
        "iso",
        "black_level",
        "white_level",
        "orientation",
        "timestamp",
        "read_seconds",
        "peak_rss_mb",
    ]
    for key in keys:
        if key in meta:
            print(f"{key}: {meta[key]}")


def _import_rawpy():
    try:
        import rawpy  # type: ignore
    except ImportError:
        print(
            "错误：未安装 rawpy（LibRaw 绑定）。\n"
            "请执行: pip install -r ml-lab/requirements.txt\n"
            "安装失败时请记录到 docs/DECISIONS.md；不要改为手写 ARW decoder。",
            file=sys.stderr,
        )
        return None
    return rawpy


def load_bayer_and_metadata(path: Path) -> tuple[Any, dict[str, Any]]:
    """Read visible Bayer + structured metadata. Not a custom decoder."""
    rawpy = _import_rawpy()
    if rawpy is None:
        raise RuntimeError("rawpy 未安装。请执行: pip install -r ml-lab/requirements.txt")
    raw = rawpy.imread(str(path))
    try:
        exif = read_exif_fields(path)
        meta = extract_metadata(raw, path, exif=exif)
        bayer = raw.raw_image_visible.copy()
        meta["bayer_dtype"] = str(bayer.dtype)
        meta["bayer_shape"] = [int(bayer.shape[0]), int(bayer.shape[1])]
        return bayer, meta
    finally:
        raw.close()


def run_read(path: Path, save_bayer: Path | None, preview: Path | None, as_json: bool) -> int:
    rawpy = _import_rawpy()
    if rawpy is None:
        return 1

    try:
        import numpy as np
    except ImportError:
        print("错误：未安装 numpy。请执行: pip install -r ml-lab/requirements.txt", file=sys.stderr)
        return 1

    started = time.perf_counter()
    try:
        raw = rawpy.imread(str(path))
    except Exception as exc:  # LibRawError and file errors
        print(f"错误：rawpy 无法读取该文件（不是有效 RAW 或 LibRaw 不支持）: {path}", file=sys.stderr)
        print(f"原因: {exc}", file=sys.stderr)
        return 1

    try:
        exif = read_exif_fields(path)
        meta = extract_metadata(raw, path, exif=exif)
        bayer = raw.raw_image_visible.copy()
        meta["bayer_dtype"] = str(bayer.dtype)
        meta["bayer_shape"] = [int(bayer.shape[0]), int(bayer.shape[1])]
        meta["read_seconds"] = round(time.perf_counter() - started, 4)
        meta["peak_rss_mb"] = peak_rss_mb()
        meta["platform"] = platform.platform()

        if save_bayer is not None:
            save_bayer.parent.mkdir(parents=True, exist_ok=True)
            np.save(str(save_bayer), bayer)
            meta["bayer_npy"] = str(save_bayer)

        if preview is not None:
            rgb = raw.postprocess(half_size=True, output_bps=8, no_auto_bright=False)
            try:
                from PIL import Image
            except ImportError:
                print("错误：写出预览需要 Pillow。请执行: pip install -r ml-lab/requirements.txt", file=sys.stderr)
                return 1
            preview.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgb).save(preview)
            meta["preview_path"] = str(preview)
            meta["preview_shape"] = [int(rgb.shape[0]), int(rgb.shape[1])]

        print_metadata(meta, as_json=as_json)
        return 0
    finally:
        raw.close()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.arw_path:
        parser.print_help(sys.stderr)
        print("\n错误：未提供 ARW 文件路径。本实验不会假装成功。", file=sys.stderr)
        return 2

    path = Path(args.arw_path)
    if not path.is_file():
        print(f"错误：文件不存在: {path}", file=sys.stderr)
        print("将 Sony A6700 的 .ARW 放到 test-data/a6700/scene01/（命名 scene01_f01_iso3200.ARW）后重试。", file=sys.stderr)
        return 1

    save_bayer = Path(args.save_bayer) if args.save_bayer else None
    preview = Path(args.preview) if args.preview else None
    return run_read(path, save_bayer=save_bayer, preview=preview, as_json=args.json)


if __name__ == "__main__":
    raise SystemExit(main())
