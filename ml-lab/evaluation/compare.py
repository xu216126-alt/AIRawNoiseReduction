"""Compare identity / traditional Gaussian / optional AI on the same val patches."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np

from evaluation.baseline import gaussian_bayer, identity_bayer
from evaluation.metrics import mean_scores, score_pair
from training.dataset import PatchRef, collect_patch_refs, load_bayer_pair

USAGE_HINT = """用法:
  python scripts/compare_baseline.py --val ml-lab/datasets/generated/scene03/patches
  python scripts/compare_baseline.py --val <patches> --ckpt models/a6700/model-v001/weights.pt --limit-patches 32

对同一批 leave-one-out val patch 比较：
  A. 原始 noisy（identity）
  B. 传统 baseline（packed RGGB 分通道高斯）
  C. 当前 AI 权重（可选 --ckpt）

没有 patch 时以非 0 退出，不会假装对比成功。
Cloud / 无真实数据时可用 unittest 里的 mock 测通本接口。
"""


def _maybe_ai_fn(ckpt: Path | None) -> Callable[[np.ndarray], np.ndarray] | None:
    if ckpt is None:
        return None
    from training.infer import load_checkpoint, infer_bayer

    model, device, _cfg = load_checkpoint(ckpt)
    return lambda mosaic: infer_bayer(model, mosaic, device)


def compare_refs(
    refs: list[PatchRef],
    ckpt: Path | None = None,
    sigma: float = 1.0,
) -> dict[str, Any]:
    ai_fn = _maybe_ai_fn(ckpt)
    buckets: dict[str, list[dict[str, float]]] = {
        "identity": [],
        "gaussian": [],
    }
    if ai_fn is not None:
        buckets["ai_v001"] = []

    for ref in refs:
        noisy, clean = load_bayer_pair(ref)
        buckets["identity"].append(score_pair(identity_bayer(noisy), clean))
        buckets["gaussian"].append(score_pair(gaussian_bayer(noisy, sigma=sigma), clean))
        if ai_fn is not None:
            buckets["ai_v001"].append(score_pair(ai_fn(noisy), clean))

    methods = {name: mean_scores(rows) for name, rows in buckets.items()}
    return {
        "n_patches": len(refs),
        "gaussian_sigma": sigma,
        "methods": methods,
        "notes": [
            "指标在线性 Bayer [0,1] 上计算，不是 demosaic 后的 RGB。",
            "2 个场景会过拟合；本表只证明对比接口能跑，不是产品画质结论。",
        ],
    }


def format_table(payload: dict[str, Any]) -> str:
    lines = [
        f"n_patches={payload['n_patches']}  gaussian_sigma={payload['gaussian_sigma']}",
        f"{'method':<14} {'L1':>10} {'MSE':>12} {'PSNR':>8}",
        "-" * 48,
    ]
    for name, row in payload["methods"].items():
        if row["n"] == 0 or row["l1"] is None:
            lines.append(f"{name:<14} {'n/a':>10} {'n/a':>12} {'n/a':>8}")
            continue
        lines.append(f"{name:<14} {row['l1']:10.6f} {row['mse']:12.6e} {row['psnr']:8.3f}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compare_baseline.py",
        description="Phase 2: identity / 传统高斯 / AI 在同一 val patch 上对比。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--val", required=False, help="val patch 根目录（只收 *_loo_*）")
    parser.add_argument("--ckpt", default=None, help="可选 AI 权重（不覆盖旧版本目录）")
    parser.add_argument("--limit-patches", type=int, default=None)
    parser.add_argument("--sigma", type=float, default=1.0, help="packed 分通道高斯 sigma")
    parser.add_argument("--json-out", default=None, help="可选写出对比 JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.val:
        parser.print_help(sys.stderr)
        print("\n错误：未提供 --val。没有 patch 时不会假装对比成功。", file=sys.stderr)
        return 2

    root = Path(args.val)
    if not root.is_dir():
        print(f"错误：目录不存在: {root}", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    refs = collect_patch_refs(root, limit=args.limit_patches)
    if not refs:
        print(f"错误：在 {root} 下没有找到 *_loo_* patch。已排除 cross-iso / scene01。", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    ckpt_path = Path(args.ckpt) if args.ckpt else None
    if ckpt_path is not None and not ckpt_path.is_file():
        print(f"错误：权重不存在: {ckpt_path}", file=sys.stderr)
        return 1

    try:
        payload = compare_refs(refs, ckpt=ckpt_path, sigma=args.sigma)
    except Exception as exc:
        print(f"错误：对比失败: {exc}", file=sys.stderr)
        return 1

    print(format_table(payload))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"json: {out}")
    return 0
