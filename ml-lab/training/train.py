"""Minimal Mac-side Bayer denoiser training loop."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from evaluation.baseline import gaussian_bayer
from evaluation.compare import compare_refs, format_table
from training.constants import DEFAULT_DEPTH, DEFAULT_WIDTH, MODEL_VERSION
from training.dataset import PatchRef, collect_patch_refs, load_packed_pair, summarize_refs
from training.device import pick_device
from training.preview import save_preview_row

USAGE_HINT = """用法:
  # 冒烟（先跑这个，M1 大约 2–5 分钟）
  python scripts/train_denoise.py \\
    --train ml-lab/datasets/generated/scene02/patches \\
    --val ml-lab/datasets/generated/scene03/patches \\
    --epochs 2 --limit-patches 256

  # 全量（同一划分；M1 会慢，请先冒烟）
  python scripts/train_denoise.py \\
    --train ml-lab/datasets/generated/scene02/patches \\
    --val ml-lab/datasets/generated/scene03/patches \\
    --epochs 2

只收目录名匹配 *_loo_* 的 pair，排除 *cross-iso* / *__clean_iso* / scene01。
train=scene02、val=scene03（跨场景）。不要把同一场景 patch 随机混进 val。
默认写出 models/a6700/model-v001/（权重 gitignore；旧版本目录不要覆盖）。
没有 loo patch 时以非 0 退出，不会假装训练成功。
"""

DEFAULT_OUT = Path("models/a6700") / MODEL_VERSION


def _require_torch():
    try:
        import torch
    except ImportError:
        print("错误：未安装 torch。请运行: pip install -r ml-lab/requirements.txt", file=sys.stderr)
        print("Mac M1：上面这条会装到带 MPS 的轮子。不要为了训练再装 lightning/wandb。", file=sys.stderr)
        return None
    return torch


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="train_denoise.py",
        description="Phase 2: 最小 Bayer residual denoiser 训练。",
        epilog=USAGE_HINT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--train", required=False, help="train patch 根目录（scene02/patches）")
    parser.add_argument("--val", default=None, help="val patch 根目录（scene03/patches，跨场景）")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--limit-patches", type=int, default=None, help="每个 split 最多用前 N 个 patch（冒烟）")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default=None, help="mps / cpu / cuda；默认自动选")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="模型版本目录，默认 model-v001")
    parser.add_argument("--preview", type=int, default=4, help="val 上保存几张对比预览（0 关闭）")
    parser.add_argument("--compare-limit", type=int, default=16, help="传统 baseline 对比的 val patch 数")
    parser.add_argument("--no-compare", action="store_true", help="跳过传统 baseline 对比")
    return parser


class PackedPatchDataset:
    def __init__(self, refs: list[PatchRef]) -> None:
        self.refs = refs

    def __len__(self) -> int:
        return len(self.refs)

    def __getitem__(self, index: int) -> tuple[Any, Any]:
        noisy, clean = load_packed_pair(self.refs[index])
        return noisy, clean


def _collate(batch: list[tuple[np.ndarray, np.ndarray]], torch: Any) -> tuple[Any, Any]:
    noisy = torch.from_numpy(np.stack([item[0] for item in batch], axis=0))
    clean = torch.from_numpy(np.stack([item[1] for item in batch], axis=0))
    return noisy, clean


def _set_seed(torch: Any, seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)


def _evaluate(model: Any, loader: Any, device: str, torch: Any) -> dict[str, float]:
    model.eval()
    total_l1 = 0.0
    total_mse = 0.0
    n = 0
    with torch.no_grad():
        for noisy, clean in loader:
            noisy = noisy.to(device)
            clean = clean.to(device)
            pred = model(noisy)
            total_l1 += float(torch.mean(torch.abs(pred - clean)).item()) * noisy.shape[0]
            total_mse += float(torch.mean((pred - clean) ** 2).item()) * noisy.shape[0]
            n += noisy.shape[0]
    if n == 0:
        return {"l1": float("nan"), "mse": float("nan")}
    return {"l1": total_l1 / n, "mse": total_mse / n}


def _write_previews(model: Any, refs: list[PatchRef], out_dir: Path, device: str, torch: Any, count: int) -> list[str]:
    if count <= 0 or not refs:
        return []
    from training.infer import infer_bayer

    written: list[str] = []
    preview_dir = out_dir / "previews"
    for i, ref in enumerate(refs[:count]):
        noisy, clean = np.load(str(ref.noisy_npy)), np.load(str(ref.clean_npy))
        pred = infer_bayer(model, noisy, device)
        traditional = gaussian_bayer(np.asarray(noisy, dtype=np.float32))
        dest = preview_dir / f"val_{i:02d}_{ref.pair_id}_{ref.index:04d}.jpg"
        save_preview_row(dest, [noisy, pred, traditional, clean])
        written.append(str(dest))
    return written


def run_training(
    args: argparse.Namespace,
    train_refs: list[PatchRef] | None = None,
    val_refs: list[PatchRef] | None = None,
) -> dict[str, Any]:
    torch = _require_torch()
    if torch is None:
        raise RuntimeError("torch 未安装")

    train_root = Path(args.train)
    if train_refs is None:
        train_refs = collect_patch_refs(train_root, limit=args.limit_patches)
    if not train_refs:
        raise FileNotFoundError(f"train 下没有 *_loo_* patch: {train_root}")

    if val_refs is None:
        val_refs = []
        if args.val:
            val_root = Path(args.val)
            if not val_root.is_dir():
                raise FileNotFoundError(f"val 目录不存在: {val_root}")
            val_refs = collect_patch_refs(val_root, limit=args.limit_patches)
            if not val_refs:
                raise FileNotFoundError(f"val 下没有 *_loo_* patch: {val_root}")

    device = args.device or pick_device(torch)
    _set_seed(torch, args.seed)

    train_ds = PackedPatchDataset(train_refs)
    train_loader = torch.utils.data.DataLoader(
        train_ds,
        batch_size=max(1, args.batch_size),
        shuffle=True,
        num_workers=0,
        collate_fn=lambda batch: _collate(batch, torch),
    )
    val_loader = None
    if val_refs:
        val_loader = torch.utils.data.DataLoader(
            PackedPatchDataset(val_refs),
            batch_size=max(1, args.batch_size),
            shuffle=False,
            num_workers=0,
            collate_fn=lambda batch: _collate(batch, torch),
        )

    from training.model import build_model, model_config

    model = build_model(width=args.width, depth=args.depth).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    history: list[dict[str, Any]] = []
    for epoch in range(1, args.epochs + 1):
        model.train()
        running = 0.0
        seen = 0
        t0 = time.perf_counter()
        for noisy, clean in train_loader:
            noisy = noisy.to(device)
            clean = clean.to(device)
            pred = model(noisy)
            loss = torch.mean(torch.abs(pred - clean))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            running += float(loss.item()) * noisy.shape[0]
            seen += noisy.shape[0]
        train_l1 = running / max(seen, 1)
        val_scores = _evaluate(model, val_loader, device, torch) if val_loader is not None else {"l1": None, "mse": None}
        elapsed = time.perf_counter() - t0
        row = {
            "epoch": epoch,
            "train_l1": train_l1,
            "val_l1": val_scores["l1"],
            "val_mse": val_scores["mse"],
            "seconds": elapsed,
            "device": device,
        }
        history.append(row)
        val_txt = ""
        if val_scores["l1"] is not None:
            val_txt = f" val_l1={val_scores['l1']:.6f} val_mse={val_scores['mse']:.6e}"
        print(
            f"epoch {epoch}/{args.epochs} train_l1={train_l1:.6f}{val_txt} "
            f"time={elapsed:.1f}s device={device} n_train={len(train_refs)}"
        )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    config = model_config(width=args.width, depth=args.depth)
    config.update(
        {
            "train_root": str(train_root),
            "val_root": str(args.val) if args.val else None,
            "split": {
                "train": "scene02 *_loo_* (caller path)",
                "val": "scene03 *_loo_* (caller path; cross-scene)",
                "exclude": ["scene01", "*cross-iso*", "*__clean_iso*"],
            },
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "lr": args.lr,
            "limit_patches": args.limit_patches,
            "device": device,
            "created": datetime.now(timezone.utc).isoformat(),
            "success_bar": "训得动 + val loss 下降 + 预览不崩；不是产品画质",
        }
    )
    ckpt = {
        "state_dict": {k: v.detach().cpu() for k, v in model.state_dict().items()},
        "config": config,
        "history": history,
    }
    weights_path = out_dir / "weights.pt"
    torch.save(ckpt, str(weights_path))
    (out_dir / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {weights_path}")
    print(f"wrote {out_dir / 'config.json'}")

    previews: list[str] = []
    if val_refs and args.preview > 0:
        try:
            previews = _write_previews(model, val_refs, out_dir, device, torch, args.preview)
            for path in previews:
                print(f"preview (verification-only, Bayer→简单 RGB): {path}")
        except Exception as exc:
            print(f"警告：预览失败（训练本身已完成）: {exc}", file=sys.stderr)

    compare_payload = None
    if val_refs and not args.no_compare:
        compare_refs_limit = val_refs[: max(0, args.compare_limit)]
        if compare_refs_limit:
            compare_payload = compare_refs(compare_refs_limit, ckpt=weights_path, sigma=1.0)
            print(format_table(compare_payload))
            (out_dir / "compare.json").write_text(
                json.dumps(compare_payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    return {
        "out_dir": str(out_dir),
        "weights": str(weights_path),
        "train": summarize_refs(train_refs),
        "val": summarize_refs(val_refs),
        "history": history,
        "previews": previews,
        "compare": compare_payload,
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.train:
        parser.print_help(sys.stderr)
        print("\n错误：未提供 --train。没有 loo patch 时不会假装训练成功。", file=sys.stderr)
        return 2
    if args.epochs < 1:
        print("错误：--epochs 必须 >= 1", file=sys.stderr)
        return 2
    if args.limit_patches is not None and args.limit_patches < 1:
        print("错误：--limit-patches 必须 >= 1", file=sys.stderr)
        return 2

    train_root = Path(args.train)
    if not train_root.is_dir():
        print(f"错误：目录不存在: {train_root}", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    train_refs = collect_patch_refs(train_root, limit=args.limit_patches)
    if not train_refs:
        print(f"错误：在 {train_root} 下没有找到 *_loo_* patch。已排除 cross-iso / scene01。", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1

    val_refs: list[PatchRef] = []
    if args.val:
        val_root = Path(args.val)
        if not val_root.is_dir():
            print(f"错误：val 目录不存在: {val_root}", file=sys.stderr)
            print(USAGE_HINT, file=sys.stderr)
            return 1
        val_refs = collect_patch_refs(val_root, limit=args.limit_patches)
        if not val_refs:
            print(f"错误：在 {val_root} 下没有找到 *_loo_* patch。已排除 cross-iso / scene01。", file=sys.stderr)
            print(USAGE_HINT, file=sys.stderr)
            return 1

    if _require_torch() is None:
        return 2

    try:
        run_training(args, train_refs=train_refs, val_refs=val_refs)
    except FileNotFoundError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        print(USAGE_HINT, file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"错误：训练失败: {exc}", file=sys.stderr)
        return 1
    return 0
