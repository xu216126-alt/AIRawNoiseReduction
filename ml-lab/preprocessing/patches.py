"""Even-aligned Bayer patch crop from noisy/clean pairs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from preprocessing.bayer import crop_even, iter_even_grid

USAGE_HINT = """用法:
  python scripts/build_patches.py <pairs_dir> [--size 256] [--out DIR]
  python scripts/build_patches.py --noisy a.npy --clean b.npy --size 256 --out DIR

从成对 Bayer（float32 线性）上切偶数对齐的 256/512 patch。
先运行 python scripts/build_pairs.py 生成 pair.json + noisy.npy + clean.npy。

没有输入或缺文件时以非 0 退出，不会假装成功。
"""

DEFAULT_SIZE = 256
ALLOWED_SIZES = (256, 512)


def extract_patches(
    noisy: np.ndarray,
    clean: np.ndarray,
    size: int,
    stride: int | None = None,
) -> list[dict[str, Any]]:
    if noisy.shape != clean.shape:
        raise ValueError(f"noisy/clean shape mismatch: {noisy.shape} vs {clean.shape}")
    height, width = noisy.shape[:2]
    patches: list[dict[str, Any]] = []
    for y, x in iter_even_grid(height, width, size, stride):
        patches.append(
            {
                "y": y,
                "x": x,
                "size": size,
                "noisy": crop_even(noisy, y, x, size),
                "clean": crop_even(clean, y, x, size),
            }
        )
    return patches


def find_pair_dirs(root: Path) -> list[Path]:
    return sorted(p.parent for p in root.rglob("pair.json"))


def load_pair_arrays(pair_dir: Path) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    meta_path = pair_dir / "pair.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    noisy_name = meta.get("noisy_npy", "noisy.npy")
    clean_name = meta.get("clean_npy", "clean.npy")
    noisy_path = pair_dir / noisy_name
    clean_path = pair_dir / clean_name
    if not noisy_path.is_file() or not clean_path.is_file():
        raise FileNotFoundError(f"pair 缺少 npy: {noisy_path} / {clean_path}")
    noisy = np.load(str(noisy_path))
    clean = np.load(str(clean_path))
    return noisy, clean, meta


def write_patches(
    out_dir: Path,
    pair_id: str,
    patches: list[dict[str, Any]],
    pair_meta: dict[str, Any],
) -> Path:
    dest = out_dir / pair_id
    dest.mkdir(parents=True, exist_ok=True)
    index: list[dict[str, Any]] = []
    for i, item in enumerate(patches):
        stem = f"{i:04d}"
        noisy_name = f"{stem}_noisy.npy"
        clean_name = f"{stem}_clean.npy"
        np.save(str(dest / noisy_name), item["noisy"])
        np.save(str(dest / clean_name), item["clean"])
        index.append(
            {
                "index": i,
                "y": item["y"],
                "x": item["x"],
                "size": item["size"],
                "noisy_npy": noisy_name,
                "clean_npy": clean_name,
            }
        )
    payload = {
        "pair_id": pair_id,
        "n_patches": len(index),
        "pair": {k: v for k, v in pair_meta.items() if k not in {"noisy_npy", "clean_npy"}},
        "patches": index,
        "bayer_phase": "even crop; same phase as source pair",
    }
    (dest / "index.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="build_patches.py",
        description="Phase 1: 从 Bayer pair 切偶数对齐 patch。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("pairs_dir", nargs="?", help="build_pairs.py 的输出目录")
    parser.add_argument("--noisy", help="单独指定 noisy.npy")
    parser.add_argument("--clean", help="单独指定 clean.npy")
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE, help="256 或 512（必须偶数）")
    parser.add_argument("--stride", type=int, default=None, help="默认等于 size（无重叠）")
    parser.add_argument("--out", default=None, help="patch 输出目录")
    return parser


def _validate_size(size: int) -> str | None:
    if size % 2 != 0 or size < 2:
        return f"错误：--size 必须是偶数且 >= 2，收到 {size}"
    if size not in ALLOWED_SIZES and size < 16:
        return f"错误：--size 过小: {size}"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.pairs_dir and not (args.noisy and args.clean):
        parser.print_help(sys.stderr)
        print("\n错误：未提供 pair 目录或 --noisy/--clean。没有数据时不会假装成功。", file=sys.stderr)
        return 2

    size_err = _validate_size(args.size)
    if size_err:
        print(size_err, file=sys.stderr)
        return 2

    jobs: list[tuple[str, np.ndarray, np.ndarray, dict[str, Any]]] = []
    try:
        if args.noisy and args.clean:
            noisy_path = Path(args.noisy)
            clean_path = Path(args.clean)
            if not noisy_path.is_file() or not clean_path.is_file():
                print(f"错误：npy 不存在: {noisy_path} / {clean_path}", file=sys.stderr)
                return 1
            jobs.append(
                (
                    noisy_path.stem,
                    np.load(str(noisy_path)),
                    np.load(str(clean_path)),
                    {"source_noisy": str(noisy_path), "source_clean": str(clean_path)},
                )
            )
        else:
            root = Path(args.pairs_dir)
            if not root.exists():
                print(f"错误：目录不存在: {root}", file=sys.stderr)
                print(USAGE_HINT, file=sys.stderr)
                return 1
            pair_dirs = find_pair_dirs(root)
            if not pair_dirs:
                print(f"错误：在 {root} 下没有找到 pair.json。请先运行 build_pairs.py。", file=sys.stderr)
                return 1
            for pair_dir in pair_dirs:
                noisy, clean, meta = load_pair_arrays(pair_dir)
                pair_id = meta.get("pair_id") or pair_dir.name
                jobs.append((pair_id, noisy, clean, meta))
    except FileNotFoundError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    out = Path(args.out) if args.out else Path("ml-lab/datasets/generated/patches")
    total = 0
    for pair_id, noisy, clean, meta in jobs:
        try:
            patches = extract_patches(noisy, clean, size=args.size, stride=args.stride)
        except ValueError as exc:
            print(f"错误：{pair_id}: {exc}", file=sys.stderr)
            return 1
        if not patches:
            print(
                f"错误：{pair_id} 尺寸 {noisy.shape} 切不出 {args.size} patch。",
                file=sys.stderr,
            )
            return 1
        write_patches(out, pair_id, patches, meta)
        total += len(patches)
        print(f"{pair_id}: {len(patches)} patches -> {out / pair_id}")

    print(f"wrote {total} patches under {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
